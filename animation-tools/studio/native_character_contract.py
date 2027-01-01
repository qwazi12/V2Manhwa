"""Canonical role inventory for explicitly requested native-generated C2/C3.

It describes the exact stage predecessors and trusted modes, not a worker,
approval or actual actor/pose evidence. Source-bound counts of views, component
parts, candidate attempts and masks are still independently derived by their
own current artifact gates. No supplied legacy sheet can satisfy these roles.
"""
from pathlib import Path
POSES=45  # AR.items canonical suite verified below; do not silently shorten.
def pose_slots():
    import articulation as AR
    names=[n for n in AR.POSES if n!='neutral']+[n+' other side' for n in AR.MIRROR]+['reach','grip']
    keys=[f'{"neutral" if y==0 else "turn"}@{y:g}' for y in AR.TURN]
    keys += [f'{n}@{y:g}' for n in names for y in (90,45)+((0,) if n=='reach' else ())]
    if len(keys)!=POSES or len(set(keys))!=POSES:raise ValueError('canonical articulation suite changed; independent contract must be updated')
    return tuple(keys)

# Exact fixed coordinator modes; future source/provider/observer workers not
# invented. None means no established closed worker mode for that role.
MODES={
 'original-design-intent':'original-design-intent',
 'character-source-context':'original-source', # typed-text; chapter uses CLI
 'design-work-orders':'design-jobs','design-art-jobs':'design-art-jobs','component-art-jobs':'design-art-jobs',
 'design-return-bytes':'design-art-return-bytes','component-return-bytes':'design-art-return-bytes',
 'design-raw':'design-art-raw','component-raw':'design-art-raw',
 'design-batch':'design-candidate-batch','component-batch':'design-candidate-batch','design-pack':'design-candidate-pack','component-pack':'design-candidate-pack',
 'design-observation':'generated-character-design-observation','component-observation':'generated-component-art-observation',
 'design-recipe':'character-sheet-recipe','design-view':'design-view-materialized','c2-package':'c2-unsigned-package','c2-design-draft':'c2-design-draft',
 'c2-design-set':'c2-design-set','c2-model-sheet':'c2-model-sheet','c2-sheet-unsigned':'c2-sheet-unsigned','c2-sheet-signature':'c2-sheet-signature',
 'character-sheet':'c2-sheet-approved','skeleton':'canonical-skeleton','component-recipe':'component-catalog-recipe','component-materialized':'component-materialized',
 'multiview':'multiview-component-catalog','asset-catalog':'canonical-asset-catalog','asset-pack':'canonical-asset-pack','multiview-link':'approved-multiview-asset-pack',
 'design-adoption':'candidate-design-adoption','articulation-orders':'articulation-work-orders','assembly-jobs':'articulation-assembly-jobs',
 'pose-calibration':'articulation-component-calibration','pose-plan':'articulation-pose-raster-plan','pose-layer':'articulation-pose-layer','pose-picture':'articulation-pose-picture',
 'pose-renderer-mask':'articulation-renderer-mask','pose-observer-job':'articulation-observer-job','pose-observer-acquisition':'articulation-observer-acquisition','pose-observer-response':'articulation-observer-response-source','pose-visible-mask':'articulation-pose-visible-mask','pose-observer-return':'articulation-observer-return','pose-amodal-source':'articulation-independent-amodal-source','pose-amodal-mask':'articulation-pose-amodal-mask','pose-amodal-proof':'articulation-amodal-proof','pose-observation':'articulation-pose-observation','pose-evidence':'articulation-pose-evidence','articulation':'articulation-adopt'
}

# Required independent gates; missing route is a hold, not a paper approval.
GATES={
 'original-story-source-record':{'source-context'},'chapter-source-record':{'source-context'},
 'original-design-intent':{'original-intent-data','original-design-authority'},'design-job-set':{'design-jobs'},
 'design-art-job-set':{'design-art-jobs','art-dispatch'},'design-art-return-bytes':{'design-return-source'},'design-art-raw':{'raw-provenance'},
 'design-art-candidate-set':{'design-candidate'},'design-art-candidate-pack':{'design-candidate-pack','design-measurement-intake'},
 'character-design-observation':{'design-observation-data','design-observation-review'},'character-sheet-recipe':{'design-recipe'},
 'design-view-materialized':{'view-materialized'},'c2-unsigned-package':{'c2-package'},
 'c2-design-draft':{'c2-metadata','c2-design-owner'},'c2-design-set':{'c2-metadata'},'c2-model-sheet':{'c2-metadata'},
 'c2-sheet-unsigned':{'c2-metadata','c2-sheet-owner'},'c2-sheet-signature':{'c2-sheet-signature'},
 'component-art-observation':{'component-observation-data','component-observation-review'},'component-catalog-recipe':{'component-catalog-recipe'},
 'component-materialized':{'component-materialized'},'multiview-component-catalog':{'multiview-component-data','multiview-component-owner'},
 'approved-multiview-asset-pack':{'approved-multiview-link'},'candidate-design-adoption':{'design-adoption'},
 'articulation-work-orders':{'articulation-work-orders'},'articulation-assembly-jobs':{'assembly-jobs'},
 'articulation-component-calibration':{'calibration-data'},'articulation-pose-raster-plan':{'pose-raster-plan'},
 'articulation-pose-layer':{'pose-layer'},'articulation-pose-picture':{'pose-picture'},'articulation-renderer-mask':{'renderer-mask'},
 'articulation-observer-job':{'observer-job'},'articulation-observer-return':{'observer-return'},'articulation-amodal-proof':{'amodal-proof'},'articulation-pose-observation':{'pose-observation'},
 'articulation-observer-acquisition':{'acquisition'},'articulation-observer-response-source':{'response-acquisition'},'articulation-pose-visible-mask':{'visible-acquisition'},'articulation-amodal-review-packet':{'independent-amodal-packet-review'},'articulation-pose-amodal-mask':{'amodal-intake-mask'},'articulation-independent-amodal-source':{'amodal-intake-source'},'articulation-pose-evidence':{'pose-evidence'}
}
OWNERS={'original-design-authority','c2-design-owner','c2-sheet-owner','multiview-component-owner'}
REVIEWERS={'design-measurement-intake','design-observation-review','component-observation-review','independent-amodal-packet-review'}
ART_DRAW_KINDS={'design-art-return-bytes','design-art-raw','articulation-pose-layer','articulation-renderer-mask'}

def kind_counts(*k):
    from collections import Counter
    return dict(Counter(k))

def add_source(r,source_mode):
    """Called before plan construction only in native-generated mode."""
    if source_mode=='chapter-package':
        spec=r('chapter-source-spec','intake','data',mode='source')
        archives=r('chapter-source-archives','intake','data',mode='source',many=True)
        r('character-source-context','intake','chapter-source-record',direct=('source','chapter-panels',spec,archives),workers=('series/chapter_source_record.py','plan/chapter_scene_record.py'))

def actor_of(role):
    name,sep,actor=role.partition('@')
    if not sep:return None
    if name in ('pose-plan','pose-layer','pose-picture','pose-renderer-mask','pose-mask','pose-observation','pose-evidence','pose-observer-job','pose-observer-acquisition','pose-observer-response','pose-visible-mask','pose-observer-return','pose-amodal-packet','pose-amodal-source','pose-amodal-mask','pose-amodal-proof'):return actor.rsplit(':',1)[0]
    return actor

def build(r,source_mode,cast,*,mouth_source=()):
    """Called after plan; returns exact per-actor (sheet/rig/articulation/pack)."""
    from itertools import chain
    original=source_mode=='typed-text'
    if original:
        r('character-source-context','intake','original-story-source-record',direct=('source','source-normalized','reading-comparison','plan'),workers=('series/original_source_record.py',),exact_parents=kind_counts('data','story-source','story-reading','plan-2'))
        r('design-work-profile','character-design','data',mode='source',optional=True)
        r('original-design-choices','intake','data',mode='source')
        r('original-design-intent','character-design','original-design-intent',
          direct=('character-source-context','source','plan','original-design-choices'),
          workers=('assets/original_design_intent_worker.py',),
          exact_parents=kind_counts('original-story-source-record','data','plan-2','data'))
    context=('character-source-context','source')+(('original-design-intent',) if original else ())
    ctxk=('original-story-source-record','data','original-design-intent') if original else ('chapter-source-record','data')
    r('design-selection','character-design','data',mode='source')
    r('design-work-intent','character-design','data',mode='source')
    r('design-work-orders','character-design','design-job-set',direct=('plan',*context,'reader-first','reader-second','reader-reveal-register','reader-review','design-selection','design-work-intent'),guards=('design-work-profile',) if original else (),workers=('assets/design_job_worker.py',),exact_parents=kind_counts('plan-2',*ctxk,'reader-reveal-register',*(['data']*5)))
    tools=tuple(r('design-tool-'+k,'character-design',k) for k in ('provider-executable','provider-config','provider-command','provider-model'))
    for k in ('provider-auth-attestation','provider-billing-attestation','provider-quota-attestation'):
        for lane in ('design','component'):
            r(lane+'-tool-'+k,'character-design',k,many=True)


    def transport(lane,a,jobs):
        attest=tuple(lane+'-tool-'+k for k in ('provider-auth-attestation','provider-billing-attestation','provider-quota-attestation'))
        def t(name):return lane+'-'+name+'@'+a
        def v(name,kind,**kw):return r(t(name),'character-design',kind,**kw)
        pr=v('provider-request','provider-request',direct=(jobs,*tools),many=True)
        ex=v('executor','provider-executor-attestation',any_anc=(pr,),many=True)
        ready=v('studio-readiness','studio-readiness',any_anc=(ex,),many=True)
        budget=v('budget','provider-budget',any_=(pr,),many=True,exact_parents={'provider-request':1})
        flight=v('preflight','provider-preflight',any_=(pr,*attest),many=True,exact_parents=kind_counts('provider-request','provider-auth-attestation','provider-billing-attestation','provider-quota-attestation'))
        readiness=v('readiness','provider-readiness',any_=(pr,ready),many=True,exact_parents=kind_counts('provider-request','studio-readiness'))
        led=v('ledger','provider-ledger',any_=(pr,budget),many=True)
        auth=v('authorization','art-execution-authorization',direct=(jobs,),any_=(pr,budget,flight,readiness,led),any_anc=(ex,),many=True,workers=('finish/art_execution.py',),exact_parents=kind_counts('design-art-job-set','provider-request','provider-budget','provider-preflight','provider-readiness','provider-ledger'))
        start=v('started','provider-process-start-attestation',any_=(auth,ex),many=True,workers=('studio/art_executor_runtime.py',))
        content=v('terminal-content','provider-terminal-delivery-evidence',direct=(jobs,),any_=(auth,),any_anc=(start,),many=True,exact_parents=kind_counts('design-art-job-set','art-execution-authorization'))
        term=v('terminal','provider-terminal-attestation',any_=(auth,content),any_anc=(start,),many=True,exact_parents=kind_counts('art-execution-authorization','provider-terminal-delivery-evidence'))
        bill=v('billing-record','provider-billing-record',any_=(auth,),many=True,exact_parents={'art-execution-authorization':1})
        bs=v('billing-source','provider-charge-source',any_=(auth,pr,bill),many=True,exact_parents=kind_counts('art-execution-authorization','provider-request','provider-billing-record'))
        charge=v('charge','provider-charge-attestation',any_=(auth,term,bs),many=True,exact_parents=kind_counts('art-execution-authorization','provider-terminal-attestation','provider-charge-source'))
        settle=v('settlement','provider-settlement-attestation',any_=(auth,term,charge,content),many=True,exact_parents=kind_counts('art-execution-authorization','provider-terminal-attestation','provider-charge-attestation','provider-terminal-delivery-evidence'))
        terminal=(auth,content,term,charge,settle)
        terminal_k=kind_counts('design-art-job-set','art-execution-authorization','provider-terminal-delivery-evidence','provider-terminal-attestation','provider-charge-attestation','provider-settlement-attestation')
        source=v('return-bytes','design-art-return-bytes',direct=(jobs,),any_=terminal,many=True,workers=('assets/design_returns.py',),exact_parents=terminal_k)
        raw=v('raw','design-art-raw',direct=(jobs,),any_=(*terminal,source),many=True,workers=('assets/design_returns.py',),exact_parents={**terminal_k,'design-art-return-bytes':1})
        batch=v('batch','design-art-candidate-set',direct=(jobs,),any_=(*terminal,raw),many=True,workers=('assets/design_returns.py',))
        pack=v('pack','design-art-candidate-pack',direct=(jobs,batch),workers=('assets/design_returns.py',))
        return raw,pack

    sheets=[];rigs=[];arts=[];packs=[]
    for a in cast:
        def n(name):return name+'@'+a
        def v(name,kind,**kw):return r(n(name),'character-design',kind,**kw)
        di=v('design-dispatch-intent','data',mode='source')
        dj=v('design-art-jobs','design-art-job-set',direct=('design-work-orders',di,*(('source','original-design-intent') if original else ())),any_=(('chapter-panels',) if not original else ()),workers=('assets/design_dispatch.py',))
        raw,dp=transport('design',a,dj)
        obs=v('design-observation','character-design-observation',direct=(dj,dp,*context),workers=('assets/generated_design_observation.py',),exact_parents=kind_counts('design-art-job-set','design-art-candidate-pack',*ctxk))
        recipe=v('design-recipe','character-sheet-recipe',direct=(dj,dp,*context,obs),workers=('assets/design_adoption.py',),exact_parents=kind_counts('design-art-job-set','design-art-candidate-pack','character-design-observation',*ctxk))
        view=v('design-view','design-view-materialized',direct=(recipe,),any_=(raw,),many=True,workers=('assets/design_view_materialization.py',),exact_parents=kind_counts('character-sheet-recipe','design-art-raw'))
        pkg=v('c2-package','c2-unsigned-package',direct=(recipe,view),workers=('assets/c2_package.py',))
        draft=v('c2-design-draft','c2-design-draft',direct=(pkg,),workers=('assets/c2_metadata.py',),exact_parents={'c2-unsigned-package':1})
        des=v('c2-design-set','c2-design-set',direct=(pkg,draft),workers=('assets/c2_metadata.py',),exact_parents=kind_counts('c2-unsigned-package','c2-design-draft'))
        model=v('c2-model-sheet','c2-model-sheet',direct=(pkg,),workers=('assets/c2_metadata.py',),exact_parents={'c2-unsigned-package':1})
        uns=v('c2-sheet-unsigned','c2-sheet-unsigned',direct=(pkg,des,model),workers=('assets/c2_metadata.py',),exact_parents=kind_counts('c2-unsigned-package','c2-design-set','c2-model-sheet'))
        sig=v('c2-sheet-signature','c2-sheet-signature',direct=(pkg,des,model,uns),workers=('assets/c2_metadata.py',),exact_parents=kind_counts('c2-unsigned-package','c2-design-set','c2-model-sheet','c2-sheet-unsigned'))
        sh=v('character-sheet','character-sheet',direct=(pkg,recipe,des,model,uns,sig),workers=('assets/c2_metadata.py',),exact_parents=kind_counts('c2-unsigned-package','character-sheet-recipe','c2-design-set','c2-model-sheet','c2-sheet-unsigned','c2-sheet-signature'));sheets.append(sh)
        sk=v('skeleton','skeleton',direct=(sh,),workers=('assets/rig_successors.py',),exact_parents={'character-sheet':1});rigs.append(sk)
        ci=v('component-dispatch-intent','data',mode='source')
        cj=v('component-art-jobs','design-art-job-set',direct=(sh,sk,recipe,ci,*context,*mouth_source),any_=(view,),workers=('assets/design_dispatch.py',))
        cr,cp=transport('component',a,cj)
        co=v('component-observation','component-art-observation',direct=(cj,cp,sh,sk),workers=('assets/generated_design_observation.py',),exact_parents=kind_counts('design-art-job-set','design-art-candidate-pack','character-sheet','skeleton'))
        cre=v('component-recipe','component-catalog-recipe',direct=(cj,cp,sh,sk,co),workers=('assets/component_catalog.py',),exact_parents=kind_counts('design-art-job-set','design-art-candidate-pack','character-sheet','skeleton','component-art-observation'))
        cm=v('component-materialized','component-materialized',direct=(cre,),any_=(cr,),many=True,workers=('assets/component_catalog.py',),exact_parents=kind_counts('component-catalog-recipe','design-art-raw'))
        multi=v('multiview','multiview-component-catalog',direct=(cre,cm),workers=('assets/component_catalog.py',))
        cat=v('asset-catalog','asset-catalog',direct=(sh,sk,multi),workers=('assets/rig_successors.py',),exact_parents=kind_counts('character-sheet','skeleton','multiview-component-catalog'))
        pack=v('asset-pack','asset-pack',direct=(sh,sk,cat),workers=('assets/rig_successors.py',),exact_parents=kind_counts('character-sheet','skeleton','asset-catalog'));packs.append(pack)
        link=v('multiview-link','approved-multiview-asset-pack',direct=(cre,multi,cat,pack),workers=('assets/component_catalog.py',),exact_parents=kind_counts('component-catalog-recipe','multiview-component-catalog','asset-catalog','asset-pack'))
        adopt=v('design-adoption','candidate-design-adoption',direct=(recipe,sh,sk,pack,link),workers=('assets/design_adoption.py',),exact_parents=kind_counts('character-sheet-recipe','character-sheet','skeleton','asset-pack','approved-multiview-asset-pack'))
        arts.append(_pose_chain(r,a,sh,sk,pack,multi,link,adopt,co,cm))
    return sheets,rigs,arts,packs

def _pose_chain(r,a,sh,sk,pack,multi,link,adopt,co,cm):
    """Exact same current articulation suite for generated or re-adopted art."""
    def v(name,kind,**kw):return r(name+'@'+a,'character-design',kind,**kw)
    orders=v('articulation-orders','articulation-work-orders',direct=(sh,sk),workers=('assets/rig_successors.py',),exact_parents=kind_counts('character-sheet','skeleton'))
    jobs=v('assembly-jobs','articulation-assembly-jobs',direct=(sh,sk,orders,pack,multi,link),guards=(adopt,),workers=('assets/articulation_pipeline.py',),exact_parents=kind_counts('character-sheet','skeleton','articulation-work-orders','asset-pack','multiview-component-catalog','approved-multiview-asset-pack'))
    cal=v('pose-calibration','articulation-component-calibration',direct=(jobs,co),any_=(cm,),many=True,workers=('assets/articulation_raster.py',),exact_parents=kind_counts('articulation-assembly-jobs','component-art-observation','component-materialized'))
    evs=[]
    for slot,key in enumerate(pose_slots()):
        def p(name,kind,**kw):return r(f'{name}@{a}:{slot:02d}','character-design',kind,**kw)
        plan=p('pose-plan','articulation-pose-raster-plan',direct=(jobs,sk),any_=(cal,),workers=('assets/articulation_raster.py',))
        layers=p('pose-layer','articulation-pose-layer',direct=(jobs,plan),any_=(cm,),many=True,workers=('assets/articulation_raster.py',))
        picture=p('pose-picture','articulation-pose-picture',direct=(jobs,plan,layers),workers=('assets/articulation_raster.py',))
        renderer=p('pose-renderer-mask','articulation-renderer-mask',direct=(jobs,plan,picture),any_=(layers,),many=True,workers=('assets/articulation_raster.py',),exact_parents=kind_counts('articulation-assembly-jobs','articulation-pose-raster-plan','articulation-pose-picture','articulation-pose-layer'))
        oj=p('pose-observer-job','articulation-observer-job',direct=(jobs,picture,layers),workers=('assets/articulation_observer.py',))
        acq=p('pose-observer-acquisition','articulation-observer-acquisition',direct=(oj,picture),workers=('assets/articulation_acquisition.py',))
        visible=p('pose-visible-mask','articulation-pose-visible-mask',direct=(oj,acq),many=True,workers=('assets/articulation_acquisition.py',))
        response=p('pose-observer-response','articulation-observer-response-source',direct=(oj,acq,visible),workers=('assets/articulation_acquisition.py',))
        ore=p('pose-observer-return','articulation-observer-return',direct=(oj,response,visible),workers=('assets/articulation_observer.py',))
        # Amodal coverage is separately independently sourced/reviewed;
        # no renderer mask enters a selected observation source role.
        packet=p('pose-amodal-packet','articulation-amodal-review-packet',mode='source',many=True)
        amsource=p('pose-amodal-source','articulation-independent-amodal-source',direct=(oj,),any_=(layers,packet),many=True,workers=('assets/articulation_amodal_intake.py',),exact_parents=kind_counts('articulation-observer-job','articulation-pose-layer','articulation-amodal-review-packet'))
        amask=p('pose-amodal-mask','articulation-pose-amodal-mask',direct=(oj,),any_=(layers,packet,amsource),many=True,workers=('assets/articulation_amodal_intake.py',),exact_parents=kind_counts('articulation-observer-job','articulation-pose-layer','articulation-amodal-review-packet','articulation-independent-amodal-source'))
        aproof=p('pose-amodal-proof','articulation-amodal-proof',direct=(oj,),any_=(layers,amsource,amask),many=True,workers=('assets/articulation_observer.py',),exact_parents=kind_counts('articulation-observer-job','articulation-pose-layer','articulation-independent-amodal-source','articulation-pose-amodal-mask'))
        ob=p('pose-observation','articulation-pose-observation',direct=(oj,ore,aproof),workers=('assets/articulation_observer.py',))
        evs.append(p('pose-evidence','articulation-pose-evidence',direct=(jobs,picture,ob,layers,visible,amask),guards=(renderer,),workers=('assets/articulation_pipeline.py',)))
    ar=v('articulation','articulation',direct=(sh,sk,jobs,*evs),workers=('assets/articulation_pipeline.py',),exact_parents={'character-sheet':1,'skeleton':1,'articulation-assembly-jobs':1,'articulation-pose-evidence':len(evs)})
    return ar

def build_reuse(r,source_mode,cast,*,mouth_source=()):
    """Actual historical archive transfer -> current independent re-observation.
    Initial design work orders depend ONLY on current source/plan; they cannot
    depend on the future re-adopted pack. No provider artwork stages or old
    C2/C3 approval import substitute for exact current signed artifacts.
    """
    if source_mode!='chapter-package':raise ValueError('native-reuse requires current authorized chapter package/catalog as-of scope')
    r('design-selection','character-design','data',mode='source');r('design-work-intent','character-design','data',mode='source')
    r('design-work-orders','character-design','design-job-set',direct=('plan','character-source-context','source','reader-first','reader-second','reader-reveal-register','reader-review','design-selection','design-work-intent'),workers=('assets/design_job_worker.py',),exact_parents=kind_counts('plan-2','chapter-source-record','reader-reveal-register',*(['data']*6)))
    # One shared source root registration per prior manifest/project, even
    # when several actors use it; each archive selects exact one of each.
    hm=r('historical-prior-manifests','character-design','data',mode='source',many=True)
    hp=r('historical-prior-projects','character-design','data',mode='source',many=True)
    sheets=[];rigs=[];arts=[];packs=[]
    for a in cast:
        def v(name,kind,**kw):return r(name+'@'+a,'character-design',kind,**kw)
        intent=v('historical-transfer-intent','data',mode='source')
        archive=v('historical-character-archive','historical-character-archive',direct=('character-source-context',intent),any_=(hm,hp),workers=('assets/historical_character_archive.py',),exact_parents=kind_counts('chapter-source-record','data','data','data'))
        raw=v('historical-design-candidate','historical-character-asset-candidate',direct=(archive,),many=True,workers=('assets/historical_character_archive.py',),exact_parents={'historical-character-archive':1})
        cr=v('historical-component-candidate','historical-character-asset-candidate',direct=(archive,),many=True,workers=('assets/historical_character_archive.py',),exact_parents={'historical-character-archive':1})
        work=v('historical-readoption-jobs','historical-character-readoption-jobs',direct=(archive,'character-source-context','design-work-orders',raw,cr),workers=('assets/historical_character_readoption.py',))
        input2=v('historical-view-submission','data',mode='source',many=True)
        glob=v('historical-C2-global-measurements','data',mode='source')
        individual=v('historical-view-observation','historical-character-asset-observation',direct=(work,'character-source-context'),any_=(raw,input2),many=True,workers=('assets/historical_character_observation.py',),exact_parents=kind_counts('historical-character-readoption-jobs','chapter-source-record','historical-character-asset-candidate','data'))
        obs=v('design-observation','character-design-observation',direct=(work,'character-source-context',glob,individual),workers=('assets/historical_character_observation.py',))
        recipe=v('design-recipe','character-sheet-recipe',direct=(obs,),workers=('assets/historical_character_observation.py',),exact_parents={'character-design-observation':1})
        view=v('design-view','design-view-materialized',direct=(recipe,),any_=(raw,),many=True,workers=('assets/design_view_materialization.py',),exact_parents=kind_counts('character-sheet-recipe','historical-character-asset-candidate'))
        pkg=v('c2-package','c2-unsigned-package',direct=(recipe,view),workers=('assets/c2_package.py',))
        draft=v('c2-design-draft','c2-design-draft',direct=(pkg,),workers=('assets/c2_metadata.py',),exact_parents={'c2-unsigned-package':1})
        des=v('c2-design-set','c2-design-set',direct=(pkg,draft),workers=('assets/c2_metadata.py',),exact_parents=kind_counts('c2-unsigned-package','c2-design-draft'))
        model=v('c2-model-sheet','c2-model-sheet',direct=(pkg,),workers=('assets/c2_metadata.py',),exact_parents={'c2-unsigned-package':1})
        uns=v('c2-sheet-unsigned','c2-sheet-unsigned',direct=(pkg,des,model),workers=('assets/c2_metadata.py',),exact_parents=kind_counts('c2-unsigned-package','c2-design-set','c2-model-sheet'))
        sig=v('c2-sheet-signature','c2-sheet-signature',direct=(pkg,des,model,uns),workers=('assets/c2_metadata.py',),exact_parents=kind_counts('c2-unsigned-package','c2-design-set','c2-model-sheet','c2-sheet-unsigned'))
        sh=v('character-sheet','character-sheet',direct=(pkg,recipe,des,model,uns,sig),workers=('assets/c2_metadata.py',),exact_parents=kind_counts('c2-unsigned-package','character-sheet-recipe','c2-design-set','c2-model-sheet','c2-sheet-unsigned','c2-sheet-signature'));sheets.append(sh)
        sk=v('skeleton','skeleton',direct=(sh,),workers=('assets/rig_successors.py',),exact_parents={'character-sheet':1});rigs.append(sk)
        ci=v('historical-component-geometry-intent','data',mode='source')
        geom=v('historical-component-geometry','historical-current-component-geometry',direct=(work,sh,sk,recipe,ci,'character-source-context','source',*mouth_source),any_=(view,),workers=('assets/historical_character_observation.py',))
        input3=v('historical-component-submission','data',mode='source',many=True)
        ind3=v('historical-component-observation','historical-character-asset-observation',direct=(work,'character-source-context',geom,sh,sk),any_=(cr,input3),many=True,workers=('assets/historical_character_observation.py',),exact_parents=kind_counts('historical-character-readoption-jobs','chapter-source-record','historical-current-component-geometry','character-sheet','skeleton','historical-character-asset-candidate','data'))
        co=v('component-observation','component-art-observation',direct=(work,geom,sh,sk,ind3),workers=('assets/historical_character_observation.py',))
        cre=v('component-recipe','component-catalog-recipe',direct=(co,),workers=('assets/historical_character_observation.py',),exact_parents={'component-art-observation':1})
        cm=v('component-materialized','component-materialized',direct=(cre,),any_=(cr,),many=True,workers=('assets/component_catalog.py',),exact_parents=kind_counts('component-catalog-recipe','historical-character-asset-candidate'))
        multi=v('multiview','multiview-component-catalog',direct=(cre,cm),workers=('assets/component_catalog.py',))
        cat=v('asset-catalog','asset-catalog',direct=(sh,sk,multi),workers=('assets/rig_successors.py',),exact_parents=kind_counts('character-sheet','skeleton','multiview-component-catalog'))
        pack=v('asset-pack','asset-pack',direct=(sh,sk,cat),workers=('assets/rig_successors.py',),exact_parents=kind_counts('character-sheet','skeleton','asset-catalog'));packs.append(pack)
        link=v('multiview-link','approved-multiview-asset-pack',direct=(cre,multi,cat,pack),workers=('assets/component_catalog.py',),exact_parents=kind_counts('component-catalog-recipe','multiview-component-catalog','asset-catalog','asset-pack'))
        adopt=v('design-adoption','candidate-design-adoption',direct=(recipe,sh,sk,pack,link),workers=('assets/design_adoption.py',),exact_parents=kind_counts('character-sheet-recipe','character-sheet','skeleton','asset-pack','approved-multiview-asset-pack'))
        ar=_pose_chain(r,a,sh,sk,pack,multi,link,adopt,co,cm);arts.append(ar)
        v('character-reuse-proof','native-character-reuse-proof',direct=('plan','character-source-context','design-work-orders',archive,work,sh,sk,pack,adopt,ar),workers=('assets/native_character_reuse.py',),exact_parents=kind_counts('plan-2','chapter-source-record','design-job-set','historical-character-archive','historical-character-readoption-jobs','character-sheet','skeleton','asset-pack','candidate-design-adoption','articulation'))
    return sheets,rigs,arts,packs

REUSE_MODES=dict(MODES,**{
 'historical-character-archive':'historical-character-archive','historical-design-candidate':'historical-character-asset-candidate','historical-component-candidate':'historical-character-asset-candidate',
 'historical-readoption-jobs':'historical-character-readoption-jobs','historical-view-observation':'historical-character-asset-observation','historical-component-observation':'historical-character-asset-observation',
 'historical-component-geometry':'historical-current-component-geometry','design-observation':'historical-character-c2-observation','design-recipe':'historical-character-c2-recipe','component-observation':'historical-character-c3-observation','component-recipe':'historical-character-c3-recipe','character-reuse-proof':'native-character-reuse-proof'})
GATES.update({'historical-character-archive':{'historical-archive'},'historical-character-asset-candidate':{'historical-candidate'},'historical-character-readoption-jobs':{'historical-readoption-jobs'},'historical-character-asset-observation':{'historical-observation-data'},'historical-current-component-geometry':{'historical-component-geometry'}})

GATES['native-character-reuse-proof']={'current-reuse'}
