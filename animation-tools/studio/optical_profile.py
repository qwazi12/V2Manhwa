"""Canonical optical finishing branch. Structural inventory only.

Uses the same independently approved native request and baseline source
ledger, not a private rank/optical draft or an ordinary rendered candidate.
Missing metric observation writers are explicit production role holds.
"""
from collections import Counter
from finish import optical_face_hand as OFH,optical_mouth as OMC,mouth_calibration as MCL
from render import optical_production as OP,optical_qualification as Q,optical_review as OR,optical_parts as O,optical_auxiliary as A,native_occlusion_record as N,environment_recipe as ER,environment_visual as EV
from film import optical_master as OM
from render import optical_physical_light as L,source_shadow_proof as SSV
from render import source_shadow_request as SSR
from render import optical_metric_worker as M,optical_metric_proof as MP,optical_calibrated_acquisition as CA,optical_metric_request as MR,optical_frame_attestation_request as FR,optical_calibrated_camera_request as CR,optical_calibrated_view_request as VR,optical_calibrated_reference_request as RR

MODES=('bloodshot','optical','ordinary-prop')
WORKERS={
 OP.RAW:'render/optical_production.py',Q.SOURCE:'render/optical_production.py',Q.EXECUTION:'render/optical_production.py',
 Q.REVIEW:'render/optical_review.py',Q.KIND:'render/optical_qualification.py',OR.ADMISSION:'render/optical_review.py',
 O.KIND:'render/optical_parts.py',O.MASK:'render/optical_parts.py',O.PLATE:'render/optical_parts.py',O.VIDEO:'render/optical_parts.py',
 OM.INTENT:'film/optical_master.py',OM.MASTER:'film/optical_master.py'}
WORKERS[OFH.KIND]=OFH.WORKER
WORKERS[OMC.KIND]=OMC.WORKER
WORKERS.update({k:M.WORKER for k in M.MODES})
WORKERS.update({k:CA.WORKER for k in CA.MODES})
WORKERS[L.KIND]=L.WORKER
WORKERS[SSV.KIND]=SSV.WORKER
WORKERS[FR.KIND]=FR.WORKER
WORKERS[CR.KIND]=CR.WORKER
WORKERS[VR.KIND]=VR.WORKER
WORKERS[RR.KIND]=RR.WORKER
SCOPED={L.KIND,SSV.KIND,SSR.KIND,MR.KIND,FR.KIND,CR.KIND,VR.KIND,RR.KIND,'optical-physical-light-request'}|set(CA.MODES)|{OP.RAW,O.MASK,O.PLATE,N.KIND,N.COVER,N.DEPTH,EV.RAW_KIND,EV.OBS_KIND,EV.KIND}
# Concrete writer routes now exist, but actual independent metric/visual
# evidence and current owner approval remain unproved.
UNBUILT={L.KIND,SSV.KIND,ER.KIND,ER.PROP_KIND,EV.RAW_KIND,EV.OBS_KIND,EV.KIND,N.COVER,N.DEPTH,N.KIND}
NONOPTICAL={'ordinary-prop-visual-story-jobs','ordinary-prop-visual-story-review','ordinary-prop-actor-frame-semantics','ordinary-prop-actor-sequence-semantics','ordinary-prop-scene-visible-mask','ordinary-prop-scene-amodal-job','ordinary-prop-scene-amodal-mask','ordinary-prop-scene-empty-plate','ordinary-prop-scene-frame-acquisition','ordinary-prop-scene-frame-proof','ordinary-prop-rendered','ordinary-prop-visual-video','native-prop-contact-force-proof','ordinary-prop-amodal-capability','ordinary-prop-amodal-job','ordinary-prop-amodal-acquisition','ordinary-prop-amodal-complete','ordinary-prop-amodal-proof','prop-layer-rgba','ordinary-prop-ledger','ordinary-prop-scene','ordinary-prop-backend','ordinary-prop-render-candidate','ordinary-prop-render-readback','speech-mouth-frame-proof','speech-mouth-coverage','face-hand-frame-proof','face-hand-coverage','bloodshot-runtime-observation','bloodshot-render-candidate','bloodshot-backend','native-render-frame-observation','native-render-visible-acquisition','native-render-visible-mask','native-render-amodal-job','native-render-amodal-mask','native-render-empty-plate','rendered','video','final-mux-intent'}
OPTICAL=(set(WORKERS)-{OM.MASTER,L.KIND,SSV.KIND}-set(M.MODES)-set(CA.MODES)-{CR.KIND,VR.KIND,RR.KIND})|{OP.DELIVERY,OP.INTENT,OP.BACKEND,OR.INTENT,O.INTENT,O.DELIVERY,A.INTENT}
SHARED_METRIC_ROLES={'optical-environment-props','optical-environment-package-intent','optical-environment-measurement-intent','optical-camera-intent','optical-calibrated-view-delivery','optical-calibrated-view-intent','optical-calibrated-reference-intent','optical-calibrated-view-job','optical-calibrated-pose-view','optical-actor-reference','optical-actor-coverage-intent','optical-actor-depth-intent','optical-environment-package','optical-environment-layer','optical-environment-measurement','optical-environment-observation','optical-actor-coverage','optical-actor-depth','optical-occlusion','optical-light-design','optical-light-design-intent','optical-physical-light-intent','optical-physical-light-proof',SSV.KIND,SSV.INTENT}

# The whole-prop route is a distinct production profile. Common raster,
# renderer executable/runtime proof, world/request and observer capability
# may be shared, but no legacy flattened/observed/mixed film artifact aliases
# or optional whole-prop escape hatch are accepted.
PROP_ONLY={'ordinary-prop-playback-jobs','ordinary-prop-playback-review','ordinary-prop-owner-review-work-order'}|{k for k in NONOPTICAL if k.startswith('ordinary-prop-') or k in ('native-prop-contact-force-proof','prop-layer-rgba')}|{'ordinary-prop-master-intent','ordinary-prop-mixed-master','ordinary-prop-master-decoded'}
LEGACY_ORDINARY=(NONOPTICAL-PROP_ONLY)-{'bloodshot-runtime-observation'}
def forbidden(mode):
    if mode=='optical':return NONOPTICAL|PROP_ONLY
    if mode=='ordinary-prop':return OPTICAL|LEGACY_ORDINARY|{'bloodshotlayers','film'}
    if mode=='bloodshot':return OPTICAL|PROP_ONLY
    raise ValueError('unsupported explicit render profile')

def profile_issues(project):
    """Optional explicit project marker is a guard, not authority. Old
    projects with no marker keep their existing standalone/draft routes."""
    mode=project.get('render_mode');environment=project.get('environment_mode')
    if environment is not None and environment not in ('legacy-supplied','native-generated','supplied-source'):return ['unsupported explicit environment source profile']
    if environment=='supplied-source' and mode not in ('bloodshot','optical'):return ['supplied source background requires exact supported renderer profile']
    if mode is None:return []
    if mode not in MODES:return ['unsupported explicit render profile']
    bad=[];blocked=forbidden(mode)
    for stage in project.get('stages',[]):
        if not isinstance(stage,dict):continue
        makes=stage.get('makes');kinds={o['kind'] for o in makes if isinstance(o,dict) and isinstance(o.get('kind'),str)} if isinstance(makes,list) else set()
        if 'files' in stage and isinstance(stage.get('kind'),str):kinds.add(stage['kind'])
        if kinds&blocked:bad.append(str(stage.get('id'))+': opposite production render profile')
        if 'renderrequest' in kinds and stage.get('run')!=['{py}','render/request_production.py','approved-render-request']:
            bad.append(str(stage.get('id'))+': explicit production profile requires exact independently guarded render request')
        if 'film' in kinds:
            cmd=stage.get('run')
            if mode=='ordinary-prop':bad.append(str(stage.get('id'))+': distinct prop mixed-master is internal only; generic film release forbidden')
            if mode=='optical' and cmd!=['{py}','film/optical_master.py',OM.MASTER]:bad.append(str(stage.get('id'))+': optical film must use exact optical master worker')
            if mode=='bloodshot' and cmd==['{py}','film/optical_master.py',OM.MASTER]:bad.append(str(stage.get('id'))+': optical master in ordinary profile')
    return bad

def add_metric_roles(r,*,native=False,source_mode='typed-text',optional=False,package_role='optical-environment-package',include_package=True,packs=()):
    original=r
    def r(*args,**kwargs):
        if optional:kwargs['optional']=True
        return original(*args,**kwargs)
    p='render-request'
    # Distinct independently supplied intents bind exact source/depth
    # observations, never derived from candidate alpha or a proxy pose.
    if not native and include_package:
        r('optical-environment-props','background',ER.PROP_KIND,direct=('background-layout',),many=True,optional=True)
        r('optical-environment-package-intent','quality',M.INTENT,mode='supplied')
    if native:r('optical-environment-measurement-intent','visual-qc',MR.KIND,direct=(p,package_role),any_=('optical-environment-layer',),many=True,workers=(MR.WORKER,),exact_parents={'renderrequest':1,ER.KIND:1,EV.RAW_KIND:1})
    else:r('optical-environment-measurement-intent','quality',M.INTENT,mode='supplied',many=True)
    # Separate actual acquisition branch. It remains an input obligation
    # when actor depth is owed; absent views are a hard runtime HOLD, not
    # an invitation to synthesize unseen metric anatomy.
    if native:r('optical-camera-intent','quality',CR.KIND,direct=(p,package_role,'picture','camera','background-layout'),anc=tuple(packs),any_=('actor-raster','cel-painted'),many=True,optional=True,workers=(CR.WORKER,))
    else:r('optical-camera-intent','quality',CA.CAMERA_INTENT,mode='supplied',many=True,optional=True)
    r('optical-calibrated-view-delivery','quality',CA.DELIVERY,mode='supplied',many=True,optional=True)
    if native:r('optical-calibrated-view-intent','quality',VR.KIND,any_=('optical-calibrated-view-job','optical-calibrated-view-delivery'),many=True,optional=True,workers=(VR.WORKER,),exact_parents={CA.JOB:1,CA.DELIVERY:1})
    else:r('optical-calibrated-view-intent','quality',CA.VIEW_INTENT,mode='supplied',many=True,optional=True)
    if native:r('optical-calibrated-reference-intent','quality',RR.KIND,direct=(p,package_role,'picture','camera'),any_=('actor-raster','cel-painted','optical-calibrated-pose-view'),many=True,optional=True,workers=(RR.WORKER,))
    else:r('optical-calibrated-reference-intent','quality',CA.REF_INTENT,mode='supplied',many=True,optional=True)
    r('optical-calibrated-view-job','visual-qc',CA.JOB,direct=(p,package_role,'picture','camera','background-layout'),anc=tuple(packs),any_=('actor-raster','cel-painted','optical-camera-intent'),many=True,optional=True,workers=(CA.WORKER,))
    r('optical-calibrated-pose-view','visual-qc',CA.VIEW,any_=('optical-calibrated-view-job','optical-calibrated-view-delivery','optical-calibrated-view-intent'),many=True,optional=True,workers=(CA.WORKER,),exact_parents=dict.fromkeys((CA.JOB,CA.DELIVERY,VR.KIND if native else CA.VIEW_INTENT),1))
    r('optical-actor-reference','visual-qc',CA.REF,direct=(p,package_role,'picture','camera'),any_=('actor-raster','cel-painted','optical-calibrated-pose-view','optical-calibrated-reference-intent'),many=True,optional=True,workers=(CA.WORKER,))

    if native:
        r('optical-actor-coverage-intent','visual-qc',MR.KIND,direct=(p,'picture',package_role),many=True,workers=(MR.WORKER,))
        r('optical-actor-depth-intent','visual-qc',MR.KIND,direct=(p,package_role),any_=('optical-actor-coverage',),many=True,workers=(MR.WORKER,))
    else:
        r('optical-actor-coverage-intent','quality',M.INTENT,mode='supplied',many=True)
        r('optical-actor-depth-intent','quality',M.INTENT,mode='supplied',many=True)
    if include_package and native:
        # Current exact owner-approved typed source art (not a raw imported
        # package or late detached intent). Native package validates all
        # source refs against selected layout and source-asset ancestry.
        # Existing EV independent actual layer/metric observations consume
        # this exact package unchanged.
        from render import native_environment_package as NEP
        raw=('source','source-normalized') if source_mode=='typed-text' else ()
        scoped=('chapter-panels','chapter-source-archives') if source_mode=='chapter-package' else ()
        r(package_role,'background',ER.KIND,direct=(p,'background-layout','background-catalog',*raw),any_=(*scoped,'environment-props'),workers=(NEP.WORKER,))
    elif include_package:
        r(package_role,'background',ER.KIND,direct=(p,'background-layout','background-catalog','optical-environment-package-intent'),any_=('source','optical-environment-props'),workers=(M.WORKER,))
    r('optical-environment-layer','background',EV.RAW_KIND,direct=(p,package_role),many=True,workers=(M.WORKER,),exact_parents={'renderrequest':1,ER.KIND:1})
    r('optical-environment-measurement','visual-qc',EV.OBS_KIND,direct=(p,package_role),any_=('optical-environment-layer','optical-environment-measurement-intent'),many=True,workers=(M.WORKER,),exact_parents={'renderrequest':1,ER.KIND:1,EV.RAW_KIND:1,(MR.KIND if native else M.INTENT):1})
    r('optical-environment-observation','visual-qc',EV.KIND,direct=(p,package_role),any_=('optical-environment-layer','optical-environment-measurement'),many=True,workers=(M.WORKER,))
    r('optical-actor-coverage','visual-qc',N.COVER,direct=(p,'picture',package_role),any_=('optical-actor-coverage-intent',*(('optical-actor-reference',) if not native else ())),many=True,workers=(M.WORKER,))
    r('optical-actor-depth','visual-qc',N.DEPTH,direct=(p,package_role),any_=('optical-actor-coverage','optical-actor-depth-intent',*(('optical-actor-reference',) if not native else ())),many=True,workers=(M.WORKER,))
    r('optical-occlusion','visual-qc',N.KIND,direct=(p,package_role,'prop-layer-scope') if native else (p,package_role),any_=('optical-environment-observation',),many=True,workers=(M.WORKER,))


def add_light_roles(r,*,native=False,optional=False,package_role='optical-environment-package'):
    original=r
    def r(*args,**kwargs):
        if optional:kwargs['optional']=True
        return original(*args,**kwargs)
    p='render-request'
    if native:
        # Current layout descends exact world-directive-evidence through
        # world-directives. The independent general evidence roster is not
        # necessarily a layout ancestor and cannot substitute it.
        r('optical-light-design-intent','lighting','environment-light-authoring-request',direct=('background-layout','world-directive-evidence'),workers=('render/native_light_authoring.py',),exact_parents={'background-layout':1,'world-source-evidence':1})
        r('optical-light-design','lighting',L.E.LIGHT,direct=('background-layout','optical-light-design-intent','world-directive-evidence'),workers=('render/environment_frame_plan.py',),exact_parents={'background-layout':1,'environment-light-authoring-request':1,'world-source-evidence':1})
    else:
        r('optical-light-design-intent','quality',L.E.INTENT,mode='supplied')
        r('optical-light-design','lighting',L.E.LIGHT,direct=('background-layout','optical-light-design-intent','world-source-evidence'),workers=('render/environment_frame_plan.py',))
    if native:
        r('optical-physical-light-intent','visual-qc','optical-physical-light-request',direct=(p,package_role,'camera','optical-light-design'),any_=('optical-environment-observation','optical-occlusion','optical-actor-reference'),many=True,workers=('render/optical_light_request.py',))
    else:r('optical-physical-light-intent','quality',L.INTENT,mode='supplied',many=True)
    r('optical-physical-light-proof','visual-qc',L.KIND,direct=(p,package_role,'camera','optical-light-design'),any_=('optical-environment-observation','optical-occlusion','optical-actor-reference','optical-physical-light-intent'),many=True,workers=(L.WORKER,))
    if native:
        r(SSV.INTENT,'visual-qc',SSR.KIND,direct=(p,),any_=('optical-occlusion','optical-physical-light-proof'),many=True,optional=True,workers=(SSR.WORKER,),exact_parents=dict.fromkeys(SSR.BASE,1))
    else:
        r(SSV.INTENT,'quality',SSV.INTENT,mode='supplied',many=True,optional=True)
    r(SSV.KIND,'visual-qc',SSV.KIND,direct=(p,),any_=('optical-occlusion','optical-physical-light-proof',SSV.INTENT),many=True,optional=True,workers=(SSV.WORKER,),exact_parents=dict.fromkeys(SSV.NATIVE_ROLES if native else SSV.ROLES,1))

def add(r,rates,sound_mode,*,native=False,source_mode='typed-text',packs=(),rigs=(),audio_mode='wordless',supplied_env=False):
    p='render-request';b='layer-ledger';world_direct=('world-directive-evidence',) if native else ();world_any=() if native else ('world-source-evidence',)
    add_metric_roles(r,native=native,source_mode=source_mode,packs=packs)
    add_light_roles(r,native=native)
    r('optical-source-delivery','render',OP.DELIVERY,mode='supplied',many=True)
    r('optical-source-frame','render',OP.RAW,direct=(p,b,*world_direct),any_=(*world_any,'optical-occlusion','optical-source-delivery'),many=True,workers=(WORKERS[OP.RAW],),exact_parents={'renderrequest':1,'bloodshotlayers':1,N.KIND:1,'world-source-evidence':1,OP.DELIVERY:1})
    if native:r('optical-frame-attestation','quality',FR.KIND,direct=(p,b,'plan','shots',*world_direct),any_=(*world_any,'optical-occlusion','optical-physical-light-proof','optical-source-frame'),many=True,workers=(FR.WORKER,),exact_parents=dict.fromkeys(FR.ROLES,1))
    else:r('optical-frame-attestation','quality',OP.INTENT,mode='supplied',many=True)
    r('optical-source-proof','render',Q.SOURCE,direct=(p,b,'plan','shots','optical-occlusion','optical-physical-light-proof','optical-source-frame','optical-frame-attestation',*world_direct),any_=world_any,workers=(WORKERS[Q.SOURCE],))
    r('renderer-executable','render','bloodshot-executable',mode='supplied')
    r('optical-backend','render',OP.BACKEND,mode='supplied')
    r('optical-execution','render',Q.EXECUTION,direct=(p,'optical-source-proof','renderer-executable','optical-backend'),workers=(WORKERS[Q.EXECUTION],),exact_parents=dict.fromkeys(('renderrequest',Q.SOURCE,'bloodshot-executable',OP.BACKEND),1))
    r('optical-review-intent','quality',OR.INTENT,mode='supplied')
    r('optical-review','quality',Q.REVIEW,direct=(p,'plan','shots','optical-source-proof','optical-execution','optical-review-intent'),workers=(WORKERS[Q.REVIEW],),exact_parents=dict.fromkeys(OR.ROLES,1))
    r('optical-qualification','render',Q.KIND,direct=(p,b,'plan','shots','optical-source-proof','optical-execution','optical-review'),workers=(WORKERS[Q.KIND],),exact_parents=dict.fromkeys(Q.ROLES,1))
    r('optical-mask-delivery','quality',O.DELIVERY,mode='supplied',many=True)
    r('optical-mask','quality',O.MASK,direct=(p,b,'optical-execution'),any_=('optical-mask-delivery',),many=True,workers=(WORKERS[O.MASK],),exact_parents=dict.fromkeys(('renderrequest','bloodshotlayers',Q.EXECUTION,O.DELIVERY),1))
    r('optical-plate-intent','quality',A.INTENT,mode='supplied',many=True)
    r('optical-plate','quality',O.PLATE,direct=(p,b,'optical-source-proof','optical-execution','background-catalog'),any_=('optical-plate-intent',) if supplied_env else ('background-plates','optical-plate-intent'),anc=('background-plates','supplied-background-donor-plate') if supplied_env else (),many=True,workers=(WORKERS[O.PLATE],),exact_parents=dict.fromkeys(A.roles(O.PLATE),1))
    clips=[]
    for f in rates:clips.append(r(f'optical-clip@{f}','quality',O.VIDEO,direct=(p,'optical-execution'),rate=f,workers=(WORKERS[O.VIDEO],),exact_parents=dict.fromkeys(A.roles(O.VIDEO),1)))
    r('optical-part-intent','quality',O.INTENT,mode='supplied')
    r('optical-parts','quality',O.KIND,direct=(p,b,'optical-source-proof','optical-execution','optical-review','optical-part-intent','optical-mask','optical-plate',*clips),workers=(WORKERS[O.KIND],))
    facehand=()
    if native:
        r('optical-face-hand-coverage','quality',OFH.KIND,direct=('plan','stage','motion','camera','picture','optical-parts',*packs,*rigs),workers=(OFH.WORKER,),exact_parents={**{k:1 for k in OFH.BASE},'asset-pack':len(packs),'skeleton':len(rigs)})
        facehand=('optical-face-hand-coverage',)
    if native and audio_mode=='spoken':
        r('mouth-calibration','visual-qc',MCL.KIND,many=True,optional=True,workers=(MCL.WORKER,),exact_parents={'asset-pack':1,'approved-multiview-asset-pack':1,'multiview-component-catalog':1,'component-materialized':1})
        r('optical-mouth-coverage','quality',OMC.KIND,direct=('plan','stage','motion','camera','picture','optical-parts','audio-intent','narration',*rigs),any_=('mouth-calibration',),workers=(OMC.WORKER,))
        facehand=facehand+('optical-mouth-coverage',)
    if supplied_env:
        from world import supplied_background_frame_proof as SBFP
        r(SBFP.KIND,'visual-qc',SBFP.KIND,direct=(p,'background-requests','background-observation','background-catalog','optical-environment-package',b,'optical-source-proof','optical-execution','optical-review','optical-qualification','optical-parts','optical-occlusion'),workers=(SBFP.WORKER,))
        facehand=facehand+(SBFP.KIND,)
    sound='local-sfx-master' if sound_mode=='local-sfx' else 'sound-master'
    for f in rates:
        admission=r(f'optical-admission@{f}','quality',OR.ADMISSION,direct=(p,'shots','optical-source-proof','optical-execution','optical-review','optical-qualification','optical-parts'),rate=f,guards=facehand,workers=(WORKERS[OR.ADMISSION],),exact_parents=dict.fromkeys(OR.ADMISSION_ROLES,1))
        intent=r(f'mux-intent@{f}','finishing',OM.INTENT,direct=(admission,'sound-master'),rate=f,workers=(WORKERS[OM.INTENT],),exact_parents={OR.ADMISSION:1,sound:1})
        r(f'film@{f}','finishing','film',direct=(intent,admission,'sound-master'),rate=f,workers=(WORKERS[OM.MASTER],),exact_parents={OM.INTENT:1,OR.ADMISSION:1,sound:1})

def coordinator(role,*,native=False):
    stem=role.split('@',1)[0]
    if stem=='optical-face-hand-coverage':return OFH.KIND
    if stem=='optical-mouth-coverage':return OMC.KIND
    if stem=='mouth-calibration':return MCL.KIND
    if native and stem=='optical-light-design-intent':return 'environment-light-authoring-request'
    if native and stem==SSV.INTENT:return SSR.KIND
    if native and stem=='optical-physical-light-intent':return 'optical-physical-light-request'
    if native and stem=='optical-frame-attestation':return FR.KIND
    if native and stem=='optical-camera-intent':return CR.KIND
    if native and stem=='optical-calibrated-view-intent':return VR.KIND
    if native and stem=='optical-calibrated-reference-intent':return RR.KIND
    if native and stem in ('optical-environment-measurement-intent','optical-actor-coverage-intent','optical-actor-depth-intent'):return MR.KIND
    if native and stem=='optical-environment-package':
        from render import native_environment_package as NEP
        return NEP.MODE
    return {SSV.KIND:SSV.KIND,'optical-light-design':L.E.LIGHT,'optical-physical-light-proof':L.KIND,'optical-calibrated-view-job':CA.JOB,'optical-calibrated-pose-view':CA.VIEW,'optical-actor-reference':CA.REF,'optical-environment-package':ER.KIND,'optical-environment-layer':EV.RAW_KIND,'optical-environment-measurement':EV.OBS_KIND,'optical-environment-observation':EV.KIND,'optical-actor-coverage':N.COVER,'optical-actor-depth':N.DEPTH,'optical-occlusion':N.KIND,'optical-source-frame':OP.RAW,'optical-source-proof':Q.SOURCE,'optical-execution':Q.EXECUTION,'optical-review':Q.REVIEW,'optical-qualification':Q.KIND,'optical-mask':O.MASK,'optical-plate':O.PLATE,'optical-clip':O.VIDEO,'optical-parts':O.KIND,'optical-admission':OR.ADMISSION,'mux-intent':OM.INTENT,'film':OM.MASTER}.get(stem)

def unexpected_guards(role,selected,guards,*,native=False):
    """Only native source-package selected-stage source siblings may remain
    immutable noncode guards. They cannot satisfy an actual selected art ref."""
    noncode=[(dep,x) for dep,x in guards.values() if x['kind']!='code']
    if native and role.startswith('optical-admission@'):
        noncode=[(dep,x) for dep,x in noncode if x['kind'] not in (OFH.KIND,OMC.KIND,'supplied-background-frame-proof')]
    if native and role=='optical-environment-package':
        from render import native_environment_package as NEP
        kinds=set(NEP.SOURCE_KINDS)|{ER.PROP_KIND}
        source_deps={dep for dep,x in selected.values() if x['kind'] in kinds}
        noncode=[(dep,x) for dep,x in noncode if dep not in source_deps or x['kind'] not in kinds]
    return noncode

def exact_roles(role,kinds,*,native=False):
    """Order is part of the shipped worker contract. Variable world/actor
    evidence is counted independently; source proof later checks every frame."""
    mode=coordinator(role,native=native)
    if native and role=='optical-environment-package':
        from render import native_environment_package as NEP
        C=Counter(kinds);core={'renderrequest','background-layout','background-plate-catalog'}
        # Native package actual worker accepts dynamic exact source/prop
        # references order-independently, but never a caller-provided legacy
        # metric intent, old package, or unrelated artifact. Runtime replays
        # full exact source and asset pin roster.
        need_source=sum(C[k] for k in NEP.SOURCE_KINDS)>0
        return need_source and all(C[k]==1 for k in core) and set(C)<=core|set(NEP.SOURCE_KINDS)|{ER.PROP_KIND}
    if mode==OMC.KIND:
        C=Counter(kinds);return all(C[k]==1 for k in OMC.BASE) and C['skeleton']>0 and set(C)<=set(OMC.BASE)|{'skeleton',MCL.KIND}
    if mode==MCL.KIND:return Counter(kinds)==Counter({'asset-pack':1,'approved-multiview-asset-pack':1,'multiview-component-catalog':1,'component-materialized':1})
    if mode==OFH.KIND:
        C=Counter(kinds);return all(C[k]==1 for k in OFH.BASE) and C['asset-pack']==C['skeleton']>0 and set(C)==set(OFH.BASE)|{'asset-pack','skeleton'}
    if mode==MR.KIND:
        target={'optical-environment-measurement-intent':EV.OBS_KIND,'optical-actor-coverage-intent':N.COVER,'optical-actor-depth-intent':N.DEPTH}[role]
        return MR.source_roles(kinds)==target
    if mode in M.MODES:
        M.roles(mode,kinds)
        if mode in MR.MODES:return kinds[-1]==(MR.KIND if native else M.INTENT)
        return True
    if mode==CR.KIND:CR.source_roles(kinds);return True
    if mode==VR.KIND:VR.source_roles(kinds);return True
    if mode==RR.KIND:RR.source_roles(kinds);return True
    if mode in CA.MODES:
        CA.roles(mode,kinds)
        if mode==CA.JOB:return kinds[-1]==(CR.KIND if native else CA.CAMERA_INTENT)
        if mode==CA.VIEW:return kinds[-1]==(VR.KIND if native else CA.VIEW_INTENT)
        if mode==CA.REF:return kinds[-1]==(RR.KIND if native else CA.REF_INTENT)
        return True
    if mode==SSR.KIND:return native and kinds==SSR.BASE
    if mode==SSV.KIND:
        SSV.roles(kinds)
        return kinds==(SSV.NATIVE_ROLES if native else SSV.ROLES)
    if mode=='optical-physical-light-request':L.roles([*kinds,'optical-physical-light-request']);return True
    if mode=='environment-light-authoring-request':return kinds==['background-layout','world-source-evidence']
    if mode==L.KIND:
        L.roles(kinds);return kinds[-1]==('optical-physical-light-request' if native else L.INTENT)
    if mode==L.E.LIGHT:return kinds==['background-layout','environment-light-authoring-request' if native else L.E.INTENT,'world-source-evidence']
    if mode==OP.RAW:return kinds==['renderrequest','bloodshotlayers',N.KIND,'world-source-evidence',OP.DELIVERY]
    if mode==FR.KIND:FR.source_roles(kinds);return True
    if mode==Q.SOURCE:OP.source_roles(kinds);return kinds[-1]==(FR.KIND if native else OP.INTENT)
    if mode==Q.EXECUTION:return kinds==['renderrequest',Q.SOURCE,'bloodshot-executable',OP.BACKEND]
    if mode==Q.REVIEW:return kinds==OR.ROLES
    if mode==Q.KIND:return kinds==Q.ROLES
    if mode==OR.ADMISSION:return kinds==OR.ADMISSION_ROLES
    if mode==O.MASK:return kinds==['renderrequest','bloodshotlayers',Q.EXECUTION,O.DELIVERY]
    if mode==O.KIND:O.part_roles(kinds);return True
    if mode in A.MODES:return kinds==A.roles(mode)
    if mode in (OM.INTENT,OM.MASTER):OM.typed_roles(kinds,mode);return True
    C=Counter(kinds)
    if role=='optical-environment-package':return all(C[k]==1 for k in ('renderrequest','background-layout','background-plate-catalog')) and (C['panel']+C['data'])>0 and set(C)<=set(('renderrequest','background-layout','background-plate-catalog','panel','data',ER.PROP_KIND))
    if role=='optical-environment-observation':return C['renderrequest']==C[ER.KIND]==1 and C[EV.RAW_KIND]==C[EV.OBS_KIND]>0 and set(C)=={'renderrequest',ER.KIND,EV.RAW_KIND,EV.OBS_KIND}
    if role=='optical-occlusion':return C['renderrequest']==C[ER.KIND]==C[EV.KIND]==1 and C['bloodshot-raster']==C[N.COVER]==C[N.DEPTH] and set(C)<={'renderrequest',ER.KIND,EV.KIND,'bloodshot-raster',N.COVER,N.DEPTH}
    return True

GATES={
 ER.KIND:{'environment-source':ER.RULES,'production-visual':'not-built'},ER.PROP_KIND:{'source-art':'environment-art-return-2','environment-art-owner':'environment-art-owner-1'},
 EV.RAW_KIND:{'source-art':'not-built'},EV.OBS_KIND:{'independent-depth':'not-built'},EV.KIND:{'environment-visual':EV.RULES,'production-visual':'not-built'},
 N.COVER:{'coverage-observation':N.RULES,'independent-observer':'not-built'},N.DEPTH:{'depth-observation':N.RULES,'independent-observer':'not-built'},N.KIND:{'native-occlusion':N.RULES,'production-depth':'not-built'},
 OP.DELIVERY:{'optical-input':OP.RULES,'production-optical-delivery-owner':'owner-1'},OP.INTENT:{'optical-input':OP.RULES},OP.BACKEND:{'optical-input':OP.RULES},OP.RAW:{'optical-raw-copy':OP.RULES},
 Q.SOURCE:{'independent-optical-production-source':OP.RULES,'production-optical-source-owner':'owner-1','production-optical-source-reviewer':'review-1'},
 Q.EXECUTION:{'independent-optical-production-execution':OP.RULES,'production-optical-execution-owner':'owner-1','production-optical-execution-reviewer':'review-1'},
 OR.INTENT:{'optical-review-intent':OR.RULES},Q.REVIEW:{'independent-optical-production-review':OR.RULES,'production-optical-final-owner':'owner-1','production-optical-final-reviewer':'review-1'},Q.KIND:{'optical-qualification':Q.RULES},
 O.DELIVERY:{'optical-part-input':O.RULES,'optical-mask-delivery-owner':'owner-1'},O.INTENT:{'optical-part-input':O.RULES},O.MASK:{'optical-mask-copy':O.RULES},A.INTENT:{'optical-empty-plate-input':A.RULES},O.PLATE:{'optical-empty-plate-proof':A.RULES},O.VIDEO:{'optical-visual-video':A.RULES},
 O.KIND:{'optical-part-scope':O.RULES,'optical-rnd':O.RD.RULES+'+'+__import__('gates.bodies',fromlist=['RULES']).RULES},
 OFH.KIND:{'optical-face-hand-coverage':OFH.RULES},OMC.KIND:{'optical-mouth-coverage':OMC.RULES},OR.ADMISSION:{'optical-mux-input':OR.ADMISSION_RULES,'production-optical-admission-owner':'owner-1'},OM.INTENT:{'optical-master-intent':OM.RULES,'production-optical-master-owner':'owner-1'}}
OWNERS={g for d in GATES.values() for g,v in d.items() if v=='owner-1'}|{'environment-art-owner'}
REVIEWERS={g for d in GATES.values() for g,v in d.items() if v=='review-1'}

GATES[M.INTENT]={'optical-metric-input':M.RULES}
GATES[MR.KIND]={'metric-request':MR.RULES,MR.OWNER:MR.OWNER_RULE,MR.REVIEW:MR.REVIEW_RULE}
GATES[FR.KIND]={'frame-attestation-request':FR.RULES,FR.OWNER:FR.OWNER_RULE,FR.REVIEW:FR.REVIEW_RULE}
GATES[CR.KIND]={'calibrated-camera-request':CR.RULES,CR.OWNER:CR.OWNER_RULE,CR.REVIEW:CR.REVIEW_RULE}
GATES[VR.KIND]={'calibrated-view-request':VR.RULES,VR.OWNER:VR.OWNER_RULE,VR.REVIEW:VR.REVIEW_RULE}
GATES[RR.KIND]={'calibrated-reference-request':RR.RULES,RR.OWNER:RR.OWNER_RULE,RR.REVIEW:RR.REVIEW_RULE}
OWNERS.update((SSR.OWNER,L.REQUEST+'-owner'))
REVIEWERS.update((SSR.REVIEW,L.REQUEST+'-review'))
OWNERS.add(RR.OWNER);REVIEWERS.add(RR.REVIEW)
OWNERS.add(VR.OWNER);REVIEWERS.add(VR.REVIEW)
OWNERS.add(CR.OWNER);REVIEWERS.add(CR.REVIEW)
OWNERS.add(FR.OWNER);REVIEWERS.add(FR.REVIEW)
OWNERS.add(MR.OWNER);REVIEWERS.add(MR.REVIEW)
for k in M.MODES:GATES[k]['optical-metric-writer']=M.RULES

for k,g in [(ER.KIND,'production-visual'),(N.KIND,'production-depth'),(N.COVER,'independent-observer'),(N.DEPTH,'independent-observer'),(EV.KIND,'production-visual'),(EV.RAW_KIND,'source-art'),(EV.OBS_KIND,'independent-depth')]:GATES[k][g]=MP.RULES
GATES[CA.REF]={'calibrated-surface-proof':CA.RULES}
GATES[CA.VIEW]={'calibrated-source-acquisition':CA.RULES}
GATES[CA.JOB]={'calibrated-view-job':CA.RULES}
for k in CA.GIVEN:GATES[k]={'calibrated-source-input':CA.RULES}
GATES[CA.DELIVERY]['calibrated-view-delivery-owner']='owner-1';OWNERS.add('calibrated-view-delivery-owner')

GATES[L.KIND]={"independent-physical-light":L.RULES}
GATES[L.INTENT]={"physical-light-input":L.RULES}
GATES[L.E.INTENT]={"light-intent":L.E.RULES}
GATES[L.E.LIGHT]={"light-design":L.E.RULES,"physical-light":"environment-source-physical-light-2"}

GATES[SSV.KIND]={"independent-shadow-visibility":SSV.RULES}
GATES[SSR.KIND]={'source-shadow-request':SSR.RULES,SSR.OWNER:SSR.OWNER_RULE,SSR.REVIEW:SSR.REVIEW_RULE}
GATES[SSV.INTENT]={"source-shadow-input":SSV.RULES}
