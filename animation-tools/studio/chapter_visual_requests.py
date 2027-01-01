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
SOURCE_ROLES={'painter_model','renderer_executable','renderer_runtime'}
INPUT_ROLES={**EVIDENCE_ROLES,**MANY_ROLES,'sound_plan':'sound-plan'}
PRODUCERS={
    'cel_jobs':('jobs',),'cel_returns':('returns',),
    'cels':('production-cel-painted','production-cel-transparent'),
    'background_observation':('native-background-observation',),
    'render_request':('approved-render-request',),'ledger':('ledger',),
    'candidate':('candidate',),'rasters':('raster',),'rendered':('observed-render',),
    **{'video_'+str(r):('visual-video',) for r in RATES},
}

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

def preview_sources(previews, guide, owners, parents):
    """Bind supplied acceptances to distinct plans for this exact guide.

    The worker still independently checks the pose, complete frame roster,
    actual readbacks and signed judgement before any drawing is eligible.
    """
    rates=[];plans=set()
    for i in previews:
        out=owners[i][1]
        rate=out.get('fps')
        need(out['kind']==PVT.ACCEPT and type(rate) is int and rate in RATES and rates.count(rate)<2,
             'duplicate or foreign chapter preview rate')
        direct=[p for p in parents(i) if owners[p][1]['kind']==PVT.KIND]
        need(len(direct)==1 and direct[0] not in plans,'missing or repeated chapter preview plan')
        plan=direct[0]
        need(owners[plan][1].get('fps')==rate and
             [p for p in parents(plan) if owners[p][1]['kind']==EVIDENCE_ROLES['guide']]==[guide],
             'foreign chapter preview guide or plan rate')
        rates.append(rate);plans.add(plan)

def continue_scene(add, chapter_scope_id, local, supplied, role, by, owners, selected, guards, current):
    """Bind only current registered inputs to one canonical scene.

    The chapter scope itself includes every plan. A shared ancestor or an
    omitted guard must never qualify a different scene's picture. Trace only
    selected inputs back to the local motion, camera and shot boundaries.
    Approval receipts remain the registered caller's responsibility.
    """
    from studio import run as RUN
    need(type(supplied) is dict and set(supplied)<=set(INPUT_ROLES),'unknown chapter visual evidence role')
    scene=local['scene']
    def parents(i, mapping=selected):
        return [p for p,(_,o) in mapping[owners[i][0]].items() if o['kind']!='code']
    # The project validator has already established an acyclic graph.
    # Reuse common ancestry across the many all-rate observer records.
    from functools import lru_cache
    @lru_cache(None)
    def lineage(i):
        anchors=set()
        for p in parents(i):
            sid,o=owners[p]
            need(p in current and current[p]['kind']==o['kind'] and not by[sid].get('diagnostic'),
                 'pending, draft or stale visual ancestor '+p)
            if o['kind'] in ('motion','camera','shot-plan'):anchors.add(p)
            elif o['kind'] not in ('plan-2','stage') and p!=chapter_scope_id:anchors.update(lineage(p))
        return anchors
    def resolve(key, pin):
        i=role(pin,INPUT_ROLES[key],source=key in SOURCE_ROLES)
        if key in SOURCE_ROLES:return i
        sid,o=owners[i];st=by[sid]
        need(len(st.get('makes',[]))==1 and not st.get('diagnostic'),'single current visual output required')
        if key in ('xsheet','picture'):
            mode=NP.MODES[0 if key=='xsheet' else 1]
            need(st['run']==['{py}',NP.WORKER,'--mode',mode,'--inputs','{inputs}','--output','{stage}','--output-id',i]
                 and st['makes']==[NP.declaration(mode,i,True)],'foreign chapter exposure or picture producer')
        elif key=='sound_plan':
            need(RUN.articulation_guard_worker(st)=='sound-plan' and
                 set(parents(i,guards))==set(local['articulations']) and
                 {p for p in parents(i) if owners[p][1]['kind']=='skeleton'}==set(local['rigs']),
                 'wrong chapter sound plan producer or rig scope')
        else:
            need(RUN.coordinator_mode(st) in PRODUCERS.get(key,(INPUT_ROLES[key],)),
                 'untrusted chapter visual producer '+key)
        if key.startswith('video_'):
            need(o.get('fps')==int(key[6:]),'wrong chapter visual clip rate')
        required={'motion','shot_plan'} if key in ('xsheet','sound_plan') else {'motion','camera'}
        allowed={local.get(k) for k in ('motion','camera','shot_plan')}
        need(None not in allowed and {local[k] for k in required}<=lineage(i)<=allowed,
             'foreign or guard-only visual source for '+scene+' '+key)
        return i
    evidence={}
    for key,p in supplied.items():
        if key in MANY_ROLES:
            need(type(p) is list and p,'expected a nonempty exact visual roster '+key)
            evidence[key]=[resolve(key,x) for x in p]
        else:evidence[key]=resolve(key,p)
    if 'sound_plan' in evidence:
        sound=evidence.pop('sound_plan')
        need(local.get('sound_plan',sound)==sound,'different current chapter sound plan')
        local=dict(local,sound_plan=sound)

    # Reconstruct fixed declarations even for a declared current result.
    # add() replays the exact DG producer and rejects ambiguous duplicates.
    result=extend_local_requests(add,scene,chapter_scope_id,local,evidence,replay_existing=True)
    roles=result['roles']
    if local.get('sound_plan'):roles['sound_plan']=local['sound_plan']
    # A previously approved aggregate can stand without resupplying every
    # component, but cannot replace a different currently supplied component.
    edges={
        'cel_jobs':('xsheet','picture','painter_model'),
        'cels':('cel_jobs',),
        'cel_sequence':('cel_jobs','cels'),
        'cel_returns':('cel_jobs','cels','cel_sequence'),
        'background_observation':('picture',),
        'rasters':('render_request',),
        'ledger':('render_request','rasters'),
        'backend':('render_request','ledger','renderer_executable','renderer_runtime'),
        'face_hand_coverage':('candidate',),
        'mouth_coverage':('candidate',),
        'frame_observations':('candidate','picture','ledger'),
        'empty_plates':('candidate','picture','ledger'),
        'visible_masks':('candidate',),
        'amodal_masks':('candidate',),
        'rendered':('candidate','picture','ledger',
                    'frame_observations','empty_plates','visible_masks','amodal_masks'),
    }
    for key,required in edges.items():
        if key not in evidence:continue
        for item in evidence[key] if key in MANY_ROLES else [evidence[key]]:
            actual=parents(item)
            for name in required:
                value=roles.get(name,evidence.get(name))
                if not value:continue
                want=value if name in MANY_ROLES else [value]
                need({i for i in actual if owners[i][1]['kind']==INPUT_ROLES[name]}==set(want),
                     'wrong current '+key+' selected '+name)
    previews=evidence.get('preview_accepts',[])
    if 'cel_jobs' in evidence:
        job=evidence['cel_jobs']
        models=[i for i in parents(job) if owners[i][1]['kind']=='data']
        need(len(models)==1 and owners[models[0]][1].get('source') is True and
             set(parents(job))=={local['motion'],local['camera'],local['shot_plan'],
             roles['xsheet'],roles['picture'],*local['packs'],models[0]},
             'foreign current drawing job geometry or actor pack')
        previews=parents(job,guards)
        need(len(previews)==len(RATES)*2 and all(i in current and owners[i][1]['kind']==PVT.ACCEPT
             and {local['motion'],local['camera']}<=lineage(i)<={local['motion'],local['camera'],local['shot_plan']}
             for i in previews)
             and set(evidence.get('preview_accepts',previews))==set(previews),
             'wrong current independently reviewed preview roster')
    if previews:preview_sources(previews,roles['guide'],owners,parents)
    if 'rendered' in evidence:
        direct=parents(evidence['rendered'])
        clips=[i for i in direct if owners[i][1]['kind']=='video']
        need(len(clips)==len(RATES) and set(clips)=={roles.get('video_'+str(r)) for r in RATES},
             'observed render does not select every current scene clip')
        covered=parents(evidence['rendered'],guards)
        need({local['motion'],local['camera']}<=set(direct) and
             {INPUT_ROLES[k] for k in ('frame_observations','empty_plates')}<={owners[i][1]['kind'] for i in direct}
             and all(i in current for i in covered) and any(owners[i][1]['kind']==FH.KIND for i in covered) and
             all(evidence[k] in covered for k in ('face_hand_coverage','mouth_coverage') if k in evidence),
             'missing same-scene independent observation coverage')
    return result


def extend_local_requests(add,scene,chapter_scope_id,local,evidence_ids,*,replay_existing=False):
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
        if key in e and not replay_existing:roles[key]=e[key];return e[key]
        need(len(set([*ids,*guard]))==len([*ids,*guard]),'aliased exact selected/guard visual role '+key)
        extra=dict(params or {});extra.update({'scoped':True} if scoped else {})
        i=ident(add(scene,suffix,mode,list(ids),list(guard),params=extra))
        if key in e:need(i==e[key],'registered visual output differs from current scene declaration '+key)
        else:need(i not in vals and i not in roles.values(),'visual output aliases an existing role '+key)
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
    # The dedicated prop planner validates the current geometry and independent art roster.
    if local.get('render_mode')=='ordinary-prop':return result()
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
