"""Exact ordinary chapter visual continuation through existing departments.

The caller validates current non-draft evidence pins, source identity and
scene ancestry. These are stage declarations only, never artwork/renderer
enrollment, media authority, provider spend, or release. Missing independent
inputs produce explicit holds; no guessed drawing or foreground.
"""
from studio import role_output as RO
from finish import native_picture_record as NP,production_cels as PC
from motion import preview_technical as PVT
from film import scene_global_visual_admission as V,scene_global_visual_master as VM,scene_global_visual_review as VR
from finish import face_hand_coverage as FH,mouth_coverage as MC
from pathlib import PurePosixPath

RATES=(24,48,60)
EVIDENCE_ROLES={
 'xsheet':'xsheet','picture':'picture-plan','guide':'native-guide-numerical-record','painter_model':'data',
 'cel_jobs':PC.JOB_KIND,'cel_sequence':'native-cel-sequence-observation','cel_returns':PC.RETURN_KIND,
 'background_observation':'background-observation','native_obligation_intent':'native-obligation-intent',
 'render_request':'renderrequest','ledger':'bloodshotlayers','backend':'bloodshot-backend','candidate':'bloodshot-render-candidate',
 'renderer_executable':'bloodshot-executable','renderer_runtime':'bloodshot-runtime-observation',
 'face_hand_coverage':FH.KIND,'mouth_coverage':MC.KIND,'rendered':'rendered',
 **{'video_'+str(r):'video' for r in RATES},
}
MANY_ROLES={'preview_accepts':PVT.ACCEPT,'cels':PC.CEL_KIND,'rasters':'bloodshot-raster',
 'frame_observations':'native-render-frame-observation','visible_masks':'native-render-visible-mask','amodal_masks':'native-render-amodal-mask','empty_plates':'native-render-empty-plate'}

def need(ok,msg):
    if not ok:raise ValueError(msg)
def ident(i):RO.scoped(i,'metadata.json');return i
def evidence_id(role,i):
    # The ordinary runner names raw model data by source path and given
    # tools by kind:stem. They are input identifiers only, never output paths.
    if role=='painter_model' and isinstance(i,str) and i.startswith('src:'):
        name=i[4:];path=PurePosixPath(name)
        need(path.parts and not path.is_absolute() and path.as_posix()==name and '..' not in path.parts and '\\' not in name and '\0' not in name,'invalid registered model source')
        return i
    if role in ('renderer_executable','renderer_runtime') and isinstance(i,str) and i.startswith(EVIDENCE_ROLES[role]+':'):
        ident(i.split(':',1)[1]);return i
    return ident(i)

def extend_local_requests(add,scene,chapter_scope_id,local,evidence_ids):
    need(callable(add) and type(local) is dict and local.get('scene')==scene and type(evidence_ids) is dict and set(evidence_ids)<=set(EVIDENCE_ROLES)|set(MANY_ROLES),'exact same-scene local visual request roles required')
    ident(scene);ident(chapter_scope_id);e={}
    for k,v in evidence_ids.items():
        if k in MANY_ROLES:
            need(type(v) is list and v and all(isinstance(i,str) for i in v) and len(set(v))==len(v),'duplicate/missing exact current visual evidence roster '+k);e[k]=[ident(i) for i in v]
        else:e[k]=evidence_id(k,v)
    vals=[v for k,v in e.items() if k in EVIDENCE_ROLES]+[i for k,v in e.items() if k in MANY_ROLES for i in v]
    vals.append(chapter_scope_id)
    vals.extend(ident(local[k]) for k in ('plan','stage','motion','camera','shot_plan','sound_plan','prop_proof','state_join','source_performance','source_reaction') if local.get(k))
    roles={};holds=[]
    def hold(reason):holds.append(reason)
    def stage(key,suffix,mode,ids,guard=(),scoped=True,params=None):
        if key in e:roles[key]=e[key];return e[key]
        need(len(set([*ids,*guard]))==len([*ids,*guard]),'aliased exact selected/guard visual role '+key)
        extra=dict(params or {});extra.update({'scoped':True} if scoped else {})
        i=ident(add(scene,suffix,mode,list(ids),list(guard),params=extra))
        need(i not in vals and i not in roles.values(),'visual output aliases an existing role '+key)
        roles[key]=i;return i
    def result():
        # This is a current tuple supplied by the independently validated
        # caller, not a claim that newly declared stages already produced art.
        current={} if holds else {k:e[k] for k in ('native_obligation_intent','rendered',*('video_'+str(r) for r in RATES)) if k in e}
        return dict(roles=roles,holds=holds,current_visual=current,production_release=False,can_execute=False)
    required=('plan','stage','motion','camera','shot_plan')
    missing=[k for k in required if not local.get(k)]
    rigs=local.get('rigs',[]);arts=local.get('articulations',[]);packs=local.get('packs',[])
    for k,v in [('rigs',rigs),('articulations',arts),('packs',packs)]:
        need(type(v) is list and all(isinstance(i,str) for i in v) and len(v)==len(set(v)),'foreign or duplicate exact scene '+k)
        vals.extend(ident(i) for i in v)
    need(len(vals)==len(set(vals)),'aliased distinct current visual evidence roles')
    if missing:return hold('missing exact source-local plan/stage/motion/camera/shot roles: '+', '.join(missing)) or result()
    if not rigs or len(rigs)!=len(arts) or len(packs)!=len(rigs):return hold('exact current local skeleton/articulation/asset pack roster incomplete') or result()
    p,s,m,c,sh=(ident(local[k]) for k in required)
    xs=stage('xsheet','exposure',NP.MODES[0],[p,m,sh])
    pic=stage('picture','picture',NP.MODES[1],[m,c,xs,*rigs],arts)
    guide=stage('guide','guide','native-guide-numerical-record',[s,m,c,xs,pic,*rigs],arts)
    if local.get('sound_plan'):
        noi=stage('native_obligation_intent','native-obligations','native-obligation-intent',[p,m,xs,pic,ident(local['sound_plan'])])
    else:noi=None;hold('exact current local causal sound plan is missing before native obligations')
    job=e.get('cel_jobs');returns=e.get('cel_returns')
    if job:roles['cel_jobs']=job
    if returns:roles['cel_returns']=returns
    if not job and not returns:
        # The worker independently verifies both poses for each export rate.
        if e.get('painter_model') and len(e.get('preview_accepts',[]))==2*len(RATES):
            job=stage('cel_jobs','cel-jobs','jobs',[m,c,xs,pic,sh,e['painter_model'],*packs],e['preview_accepts'])
        else:hold('actual independent full native guide/physical-held preview acceptance and scoped approved painter input still required')
    if not returns and job and e.get('cels') and e.get('cel_sequence'):
        returns=stage('cel_returns','cel-returns','returns',[job,*e['cels'],e['cel_sequence']])
    if not returns:hold('actual independently approved complete returned character drawings and sequence observations required')
    # Current ordinary whole-source visual backend supports only approved
    # native no-moving-prop ledger; never infer no props from missing rasters.
    if type(local.get('prop_count')) is not int or local['prop_count']!=0:
        hold('ordinary source-local Bloodshot visual path needs exact no-prop source scope; actual prop-aware composition/profile separate and cannot be replaced by this renderer')
        return result()
    guard_values=[local.get(k) for k in ('prop_proof','state_join','source_performance','source_reaction')]+[noi,returns,e.get('background_observation'),chapter_scope_id]
    if not all(guard_values):hold('missing current independent prop/state/source performance/reaction/native obligations, cel returns or background observation before render request');return result()
    rq=stage('render_request','render-request','approved-render-request',[m,c,xs,pic,*packs],guard_values)
    ledger=e.get('ledger')
    if ledger:roles['ledger']=ledger
    elif e.get('rasters'):ledger=stage('ledger','layer-ledger','ledger',[rq,*e['rasters']])
    else:hold('actual current complete source-approved raster roles missing; no render ledger');return result()
    backend=e.get('backend')
    if backend:roles['backend']=backend
    elif e.get('renderer_executable') and e.get('renderer_runtime'):backend=stage('backend','backend','bloodshot-backend',[rq,ledger,e['renderer_executable'],e['renderer_runtime']])
    else:hold('actual independently enrolled fixed isolated renderer runtime evidence missing');return result()
    candidate=stage('candidate','candidate','candidate',[rq,ledger],[backend])
    clips=[]
    for r in RATES:clips.append(stage('video_'+str(r),'visual-video-'+str(r),'visual-video',[candidate,m,sh],params={'fps':r}))
    if e.get('rendered'):
        roles['rendered']=e['rendered'];return result()
    frames=e.get('frame_observations',[])
    if not frames or len(e.get('empty_plates',[]))!=len(frames) or not e.get('face_hand_coverage'):
        hold('actual complete all-rate independent frame/part/occlusion/face/hand observer evidence required');return result()
    media=[*frames,*e.get('visible_masks',[]),*e.get('amodal_masks',[]),*e.get('empty_plates',[])]
    guards=[e['face_hand_coverage']]+([e['mouth_coverage']] if 'mouth_coverage' in e else [])
    stage('rendered','observed-render','observed-render',[candidate,m,c,pic,ledger,*clips,*media],guards)
    return result()

def extend_global_requests(add,chapter_scope_id,locals,expected_scenes=None):
    need(callable(add) and type(locals) is list and locals and all(type(x) is dict and isinstance(x.get('scene'),str) and type(x.get('current_visual',{})) is dict for x in locals) and len({ident(x['scene']) for x in locals})==len(locals),'exact current canonical visual scene roster required')
    ident(chapter_scope_id);ids=[x['scene'] for x in locals]
    need(isinstance(expected_scenes,(list,tuple)) and ids==list(expected_scenes),'missing, reordered or foreign canonical scene inventory')
    required=('plan','motion','camera','shot_plan')
    current=('native_obligation_intent','rendered',*('video_'+str(r) for r in RATES))
    if not all(all(x.get(k) for k in required) and set(x.get('current_visual',{}))==set(current) for x in locals):return dict(roles={},holds=['every canonical scene requires exact current independently observed rendered result and all three decoded local clips; no partial or singleton admission'],can_execute=False,production_release=False)
    selected=[chapter_scope_id]
    for l in locals:selected.extend(ident(l[k]) for k in required);selected.extend(ident(l['current_visual'][k]) for k in current)
    need(len(selected)==len(set(selected)),'foreign/aliased exact canonical visual source scene roles')
    a=add('global','visual-admission',V.MODE,selected);out={'visual_admission':a,'rates':{}}
    for r in RATES:
        clips=[l['current_visual']['video_'+str(r)] for l in locals];c=add('global','visual-clip-'+str(r),VM.CLIP,[a,*clips],params={'fps':r});m=add('global','visual-master-'+str(r),VM.MASTER,[a,c],params={'fps':r});w=add('global','visual-review-'+str(r),VR.MODE,[a,c,m],params={'fps':r});out['rates'][str(r)]=dict(clip=c,master=m,review=w)
    return dict(roles=out,holds=['actual separate independent whole-source decoded visual review is required at each rate; no mux, release or media authority implied'],can_execute=False,production_release=False)
