"""Independent geometric acoustic perspective work order; no sound output.

A source contact patch and declared editorial listener at camera-eye are
geometry proxies, not an actual acoustic emitter or listener. Direct-path
intersections are geometric only; visual opacity is not acoustic insulation.
An explicitly authored bounded model is optional and never measured audibility,
gain automation, source/asset rights, listening or production authority.
"""
import json,hashlib,math,sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
for d in (ROOT,ROOT/'grey3d',ROOT/'character',ROOT/'gates'):
    if str(d) not in sys.path:sys.path.insert(0,str(d))
from finish import sound_spatial_context as SSC
from motion import camera as CAM,worker as W
from character import skeleton as SK
from world.visibility_worker import rotation
VERSION='source-acoustic-perspective-work-1'
REQUEST='source-acoustic-perspective-request-1'
EPS=1e-7

def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(x):return W.sha(W.canon(x))
def exact(x,keys):need(type(x) is dict and set(x)==set(keys.split()),'wrong exact perspective contract fields')
def xyz(x):
    a=np.asarray(x,float);need(a.shape==(3,) and np.isfinite(a).all() and np.max(np.abs(a))<=1e5,'invalid metric point');return a

def crossing(A,B,poly):
    """Strict finite convex planar polygon segment test with explicit ambiguity.
    Coincident/edge contact is not an inferred blocked acoustic path.
    """
    P=np.asarray(poly,float);need(P.ndim==2 and P.shape[1]==3 and 3<=len(P)<=128 and np.isfinite(P).all(),'unsupported acoustic path surface')
    n=np.cross(P[1]-P[0],P[2]-P[0]);nn=np.linalg.norm(n)
    if nn<=EPS:return 'uncertain',None
    n/=nn
    if np.max(np.abs((P-P[0])@n))>EPS:return 'uncertain',None
    E=np.roll(P,-1,axis=0)-P
    v=P[None,:,:]-P[:,None,:];sg=np.cross(E[:,None,:],v)@n
    if not (np.all(sg>=-EPS) or np.all(sg<=EPS)):return 'uncertain',None
    orient=1 if np.all(sg>=-EPS) else -1
    da=float((A-P[0])@n);db=float((B-P[0])@n)
    if da*db>0 and abs(da)>EPS and abs(db)>EPS:return 'clear',None
    den=da-db
    if abs(den)<=EPS:return ('uncertain',None) if abs(da)<=EPS else ('clear',None)
    t=da/den
    if not -EPS<=t<=1+EPS:return 'clear',None
    X=A+t*(B-A);inside=orient*(np.cross(E,X-P)@n)
    if np.any(inside< -EPS):return 'clear',None
    if np.any(inside<=EPS) or t<=EPS or t>=1-EPS:return 'uncertain',float(t)
    return 'crosses',float(t)

def declared_relative_loss(distance,reference_distance,hits,unknown):
    # Model-only relative level correction from ideal free spreading; no
    # actual SPL, spectra, room response, directivity or psychoacoustics.
    if unknown or distance<reference_distance:return None
    base=20*math.log10(distance/reference_distance)
    return [base+sum(x['loss_db_interval'][k] for x in hits) for k in (0,1)]

def pins(plan,motion,shots,camera,editorial,rigs):
    return dict(plan=sha(plan),motion=sha(motion),shots=sha(shots),camera=sha(camera),editorial=sha(editorial),
        skeletons={a:hashlib.sha256(b).hexdigest() for a,b in sorted(rigs.items())})

def derive(plan,motion,shots,camera,editorial,rigs,request):
    exact(request,'format parents cues listener model')
    need(request['format']==REQUEST and request['parents']==pins(plan,motion,shots,camera,editorial,rigs),'stale exact acoustic perspective source parents')
    need(camera['format']=='camera-1' and camera['basis']==motion['basis']=='rh-yup-m' and camera['parents']['motion_sha256']==CAM.sha(motion) and camera['parents']['stage_sha256']==motion['parents']['stage'] and camera['hz']==motion['hz'] and camera['samples_n']==motion['samples_n'],'foreign native camera clock/parents')
    need(plan['plan_sha256']==W.sha(W.canon({k:v for k,v in plan.items() if k!='plan_sha256'},ascii=False)) and shots['parents']['plan']==plan['plan_sha256'] and shots['parents']['motion']==sha(motion) and shots['parents']['stage']==motion['parents']['stage'],'foreign exact source and shots')
    listener=request['listener'];exact(listener,'kind purpose')
    need(listener['kind']=='DECLARED_EDITORIAL_CAMERA_EYE_PROXY' and isinstance(listener['purpose'],str) and listener['purpose'].strip(),'independently declared editorial listener intent required')
    cs=SSC.unique(editorial['cues']);sel=request['cues'];need(type(sel) is list and sel and len(sel)==len(set(sel)) and set(sel)<=set(cs) and len(sel)<=256,'missing, repeated or foreign cue identity')
    spatial=SSC.derive(plan,motion,shots,editorial['source_events'],editorial['cues'])
    need(set(sel)<=set(spatial),'only native foot contact cues supported')
    need(set(rigs)==set(motion['skeletons']),'wrong rig roster')
    K={}
    for a,raw in rigs.items():
        need(hashlib.sha256(raw).hexdigest()==motion['skeletons'][a]['sha256'],'stale exact rig bytes')
        K[a]=SK.Skeleton(json.loads(raw))
    O=SSC.unique(motion['objects']);S=SSC.unique(motion['surfaces']);T=SSC.unique(motion['contacts'])
    model=request['model'];loss={}
    if model is not None:
        exact(model,'kind reference_distance_m documentation transmission')
        need(model['kind']=='AUTHOR_DECLARED_DIRECT_PATH_MODEL_NOT_MEASURED' and type(model['reference_distance_m']) in (int,float) and math.isfinite(model['reference_distance_m']) and 0.01<=model['reference_distance_m']<=10 and isinstance(model['documentation'],str) and model['documentation'].strip(),'invalid explicit relative model declaration')
        need(type(model['transmission']) is list,'invalid explicit material transmission roster')
        for r in model['transmission']:
            exact(r,'surface object material loss_db_interval document_sha256')
            sid=r['surface'];need(sid in S and sid not in loss and S[sid]['object']==r['object'] and S[sid].get('material')==r['material'] and r['material'] not in (None,'not stated','unknown'),'foreign or unknown transmission material')
            lo,hi=r['loss_db_interval'];need(all(type(v) in (int,float) and math.isfinite(v) for v in (lo,hi)) and 0<=lo<=hi<=120 and isinstance(r['document_sha256'],str) and len(r['document_sha256'])==64 and all(c in '0123456789abcdef' for c in r['document_sha256']),'bounded declared transmission range and document digest required')
            loss[sid]=r
    result=[]
    for qid in sel:
        q=cs[qid];ctx=spatial[qid]
        need(q.get('source_spatial_context')==ctx and len(ctx['source_event_ids'])==1,'stale/unbound native source localization')
        i=ctx['native_i'];a=ctx['actor'];p=T[ctx['contact']]['a']['patch'];row=motion['samples'][i]['actors'][a]
        P,F=K[a].fk_local(row['root'],row['local'],frames=True)
        need(set(P)==set(row['joints']) and max(np.linalg.norm(P[j]-xyz(row['joints'][j])) for j in P)<1e-5,'native source rig/FK differs')
        need(p in K[a].patches and K[a].patches[p]['part']==T[ctx['contact']]['a']['part'],'foreign contact patch role')
        source=xyz(K[a].patch(p,P,F)['center'])
        sid=next((s['id'] for s in shots['shots'] if s['i'][0]<=i<s['i'][1]),None);need(sid is not None,'contact outside camera scope')
        cr=[r for r in camera['samples'][sid] if r['i']==i];need(len(cr)==1,'missing exact camera native listener sample');cr=cr[0];B=xyz(cr['eye_m'])
        M=CAM.projection(B,xyz(cr['target_m']),cr['horizontal_fov_deg'],camera['width'],camera['height'])
        need(np.asarray(cr['matrix']).shape==(3,4) and np.allclose(M,cr['matrix'],rtol=0,atol=1e-7),'stale camera matrix versus declared eye/target')
        distance=float(np.linalg.norm(source-B));need(EPS<distance<=1e5,'degenerate acoustic proxy path')
        hits=[];unknown=[]
        for key,s in S.items():
            obj=O[s['object']];tr=obj['transforms'];need(len(tr)==(1 if obj['static'] else motion['samples_n']),'unknown geometry transform clock')
            r=tr[0 if obj['static'] else i];poly=np.asarray(s['local'],float)@rotation(r['q']).T+xyz(r['p'])
            status,t=crossing(source,B,poly)
            # Contact receiver intersection exactly at source endpoint isn't
            # a separate transmitted-through wall. Retain explicit provenance.
            if key==ctx['receiver']['surface'] and t is not None and abs(t)<=EPS:
                continue
            if status=='clear':continue
            hits.append(dict(surface=key,object=s['object'],material=s.get('material'),fraction=t,geometry=status,acoustic_transmission=None if key not in loss else loss[key]))
            if status!='crosses' or key not in loss:unknown.append(key)
        predicted=None
        if model is not None and not unknown:
            predicted=declared_relative_loss(distance,model['reference_distance_m'],[loss[x['surface']] for x in hits],unknown)
        result.append(dict(cue=qid,source_event_ids=ctx['source_event_ids'],actor=a,contact=ctx['contact'],patch=p,native_i=i,sample=ctx['sample'],shot=sid,contact_patch_center_proxy_m=source.tolist(),editorial_listener_proxy_m=B.tolist(),distance_m=distance,geometric_intersections=hits,unknown_transmission_or_geometry=unknown,declared_model_relative_loss_db_interval=predicted,unmodelled_acoustics=['actor_and_garment_transmission','diffraction','reflection','reverberation','frequency_response','source_level','listener_directivity','post_onset_cut_perspective'],source_level_db=None,measured_audibility=None,measured_acoustic_occlusion=None,approved_mix_gain=None,approved_pan=None,status='NEEDS_REVIEW_INDEPENDENT_ACOUSTIC_PERSPECTIVE',production_eligible=False))
    return dict(format=VERSION,request_sha256=sha(request),parents=request['parents'],rows=result,authority='GEOMETRIC_AND_UNVERIFIED_DECLARED_MODEL_ONLY',production_eligible=False,automatic_mix=False)

def work_live(m,native_ids,camera_id,cue_ids,listener_purpose):
    """Standalone metadata work desk: no audio, rights, model or gain inference."""
    from finish import sound_event_reuse as RE,source_acoustic_coverage as AC
    from studio.manifest import Manifest
    from world import record_worker as REC
    m=Manifest(m.path,project=m.project,trust=m.trust);ids=[*native_ids,camera_id]
    need(len(ids)==len(set(ids)),'duplicate exact native/camera selection')
    before=RE.metadata_closure(m,ids)
    refs={i:dict(id=i,kind=before[i]['kind'],version=before[i]['version'],fp=before[i]['fp'],sha256=before[i]['sha256']) for i in native_ids}
    snap=RE.native_snapshot(m,refs);ed,D,*_=AC.native_docs(snap);C0=before[camera_id]
    need(C0['kind']=='camera' and not C0.get('draft') and m.file(camera_id).suffix=='.json','exact current camera metadata role required')
    motion_id=next(i for i,x in ed['parents'].items() if x['kind']=='motion')
    need(motion_id in m._upstream(camera_id),'camera lacks exact current movement ancestry')
    entry={camera_id:dict(path=str(m.file(camera_id)),kind=C0['kind'],version=C0['version'],fingerprint=C0['fp'],sha256=C0['sha256'],parents=C0['parents'],draws=C0.get('draws'),draft=False)}
    camera,_=W.read_json(entry,camera_id,{'camera'})
    rigs={}
    for a,r in D['motion']['skeletons'].items():
        matches=[i for i,x in snap.items() if x['kind']=='skeleton' and x['sha256']==r['sha256']]
        need(len(matches)==1,'foreign/ambiguous native rig')
        _,rigs[a]=W.read_json(snap,matches[0],{'skeleton'})
    p,motion,shots=D['plan'],D['motion'],D['shots']
    request=dict(format=REQUEST,parents=pins(p,motion,shots,camera,ed,rigs),cues=cue_ids,listener=dict(kind='DECLARED_EDITORIAL_CAMERA_EYE_PROXY',purpose=listener_purpose),model=None)
    result=derive(p,motion,shots,camera,ed,rigs,request)
    need(before==RE.metadata_closure(m,ids) and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,'current metadata changed during perspective work')
    return dict(request=request,perspective=result,registered_selection={i:dict(id=i,version=before[i]['version'],fp=before[i]['fp'],sha256=before[i]['sha256'],kind=before[i]['kind']) for i in ids},audio_bytes_read=False,production_eligible=False)
