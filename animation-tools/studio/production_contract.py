"""Canonical production inventory/graph compiler for the existing preflight.

A project is not complete just because every stage it happens to declare is
listed in a readiness contract. This independently enumerates the mandatory
native production roles from a pinned source/audio/cast/rate scope, maps them
to actual validated executable project stages and checks direct/ancestral
dependencies. The output is a preflight-compatible required-stage inventory,
never a worker, an owner approval, a gate verdict, or permission to render.

Stage-level binding is structural: actual per-panel, actor, prop, cue, drawing
and pixel coverage still belongs to current artifact gates. No fabricated
worker or role artifact is created for a missing role. Known typed parent
seams remain explicit holds; a draft diagnostic graph is not production.
"""
import argparse,ast,hashlib,json,os,sys
from collections import Counter
from dataclasses import dataclass,replace
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FORMAT='canonical-production-scope-1'
CONTRACT='production-readiness-contract-1'
REPORT='production-contract-report-1'
RULES='production-contract-12'
RATES=(24,48,60)
RAW={'code','data','report','panel'}
class ContractError(ValueError):pass
def need(ok,msg):
    if not ok:raise ContractError(msg)
def canon(o):return json.dumps(o,sort_keys=True,separators=(',',':'),allow_nan=False,ensure_ascii=True).encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def digest(o):return sha(canon(o))
def hash_ok(x):return isinstance(x,str) and len(x)==64 and all(c in '0123456789abcdef' for c in x)
def strict(raw):
    def pairs(a):
        out={}
        for k,v in a:need(k not in out,'duplicate JSON field '+k);out[k]=v
        return out
    def bad(x):raise ContractError('nonfinite JSON '+x)
    return json.loads(raw,object_pairs_hook=pairs,parse_constant=bad)
def exact(o,keys,label):need(isinstance(o,dict) and set(o)==set(keys.split()),'wrong '+label+' fields')
def ident(x):return isinstance(x,str) and bool(x.strip()) and len(x)<=100 and not any(c in x for c in '\n\r\x00@/')
def rates_of(p):
    r=p.get('fps',24);r=r if isinstance(r,list) else [r]
    need(r and all(type(x) is int and x in RATES for x in r) and len(set(r))==len(r),'invalid/duplicate declared frame rate');return sorted(r)

@dataclass(frozen=True)
class Role:
    id:str
    department:str
    kinds:tuple[tuple[str,int],...]
    direct:tuple[str,...]=()
    ancestors:tuple[str,...]=()
    any_direct:tuple[str,...]=()
    mode:str='production' # production, source, diagnostic, supplied
    many:bool=False
    rate:int|None=None
    workers:tuple[str,...]=()
    # Exact artifact-level parent kind counts, where current gate explicitly
    # rejects all non-code extras; runner stage-level sibling expansion matters.
    exact_parent_kinds:tuple[tuple[str,int],...]|None=None
    optional:bool=False
    any_ancestors:tuple[str,...]=()
    guard_direct:tuple[str,...]=() # exact mandatory guard-only dependency roles
    per_request:tuple[str,...]=() # one observation per request, never shared between jobs

def environment_profile(character_mode,render_mode,environment_mode=None):
    if environment_mode is None:return 'legacy-supplied' if character_mode=='supplied' else 'native-generated'
    need(environment_mode in ('legacy-supplied','native-generated','supplied-source'),'unsupported environment source profile')
    need((character_mode=='supplied')==(environment_mode=='legacy-supplied'),'legacy character/world route cannot substitute native metric source proofs')
    need(environment_mode!='supplied-source' or render_mode in ('bloodshot','optical'),'supplied source frame proof requires supported exact renderer profile')
    return environment_mode

def requirements(source_mode,audio_mode,cast,rates,sound_mode='procedural',character_mode='supplied',render_mode='bloodshot',environment_mode=None):
    from studio import optical_profile as OPT
    need(render_mode in OPT.MODES,'explicit supported render profile required')
    if render_mode in ('optical','ordinary-prop'):need(sorted(rates)==list(RATES),'current optical/whole-prop master requires all three native export rates')
    need(character_mode in ('supplied','native-generated','native-reuse'),'explicit supported character source mode required')
    native=character_mode!='supplied';prop_mode=render_mode=='ordinary-prop'
    environment_mode=environment_profile(character_mode,render_mode,environment_mode);supplied_env=environment_mode=='supplied-source'
    need(not prop_mode or native,'ordinary-prop production requires actual native character/world source profile')
    from studio import native_character_contract as NC
    need(sound_mode in ('procedural','local-sfx'),'explicit supported sound execution mode required')
    need(source_mode in ('typed-text','chapter-package') and audio_mode in ('spoken','wordless'),'explicit source/audio mode required')
    need(isinstance(cast,list) and cast and all(ident(x) for x in cast) and len(set(cast))==len(cast),'exact nonempty actor roster required')
    need(rates and all(type(x) is int and x in RATES for x in rates) and len(set(rates))==len(rates),'invalid rate roster')
    Q={}
    def r(i,d,k,direct=(),anc=(),any_=(),mode='production',many=False,rate=None,workers=(),exact_parents=None,optional=False,any_anc=(),guards=()):
        kinds={k:1} if isinstance(k,str) else k
        Q[i]=Role(i,d,tuple(sorted(kinds.items())),tuple(direct),tuple(anc),tuple(any_),mode,many,rate,tuple(workers),tuple(sorted(exact_parents.items())) if exact_parents is not None else None,optional,tuple(any_anc),tuple(guards))
        return i
    r('source','intake','data',mode='source')
    chapter=source_mode=='chapter-package'
    if chapter:
        r('chapter-panels','intake','panel',mode='source',many=True)
        # A previously supplied/historical raw research document does not
        # authorize a current chapter. Every production profile requires
        # the same independently replayed source and current research roles.
        NC.add_source(r,source_mode)
        r('chapter-source-integrity','intake','chapter-source-integrity',direct=('source','chapter-source-spec','chapter-source-archives','chapter-panels'),mode='diagnostic',optional=True,workers=('series/source_integrity.py',))
        r('series-research','intake','series-research',direct=('source','character-source-context'),anc=('chapter-panels',),workers=('series/research_record.py',),exact_parents={'data':1,'chapter-source-record':1})
    if chapter:
        # Optional predecessor source roles are needed only after chapter one;
        # the actual history gate judges the exact chapter horizon and refuses
        # any missing immediate predecessor. Shared current historical roots can
        # also be directly selected by the prior source replay's own gate.
        r('prior-chapter-package','intake','data',mode='source',optional=True)
        r('prior-chapter-replay-spec','intake','data',mode='source',optional=True)
        r('prior-chapter-original-data','intake','data',mode='source',many=True,optional=True)
        r('prior-chapter-panels','intake','panel',mode='source',many=True,optional=True)
        r('prior-chapter-source-context','intake','chapter-source-record',direct=('prior-chapter-package','prior-chapter-replay-spec'),workers=('plan/chapter_scene_record.py',),optional=True)
        r('prior-series-research','intake','series-research',direct=('prior-chapter-package','prior-chapter-source-context'),workers=('series/research_record.py',),exact_parents={'data':1,'chapter-source-record':1},optional=True)
        r('series-research-continuity','intake','series-research-continuity',direct=('series-research','prior-series-research'),workers=('series/research_record.py',))
        r('historical-environment-source-proof','layout','historical-environment-source-proof',direct=('prior-series-research',),any_=('prior-chapter-original-data',),many=True,optional=True,workers=('assets/environment_reuse_catalog.py',),exact_parents={'series-research':1,'data':1})
        r('historical-environment-candidate','layout','historical-environment-candidate',direct=('series-research','prior-series-research','series-research-continuity'),any_=('historical-environment-source-proof',),many=True,optional=True,workers=('assets/environment_reuse_catalog.py',),exact_parents={'series-research':2,'series-research-continuity':1,'historical-environment-source-proof':1})
        r('historical-environment-readoption','layout','historical-environment-readoption',any_=('historical-environment-candidate',),many=True,optional=True,workers=('assets/environment_reuse_catalog.py',),exact_parents={'historical-environment-candidate':1})
    norm=('source','character-source-context') if chapter else ('source',)
    r('source-normalized','intake','story-source',direct=norm,anc=('chapter-panels',) if chapter else (),workers=('studio/source_normalization.py',),exact_parents={'data':1,**({'chapter-source-record':1} if chapter else {})})
    if native:
        r('reader-roster','intake','data',mode='supplied')
        r('reader-work-orders','intake','reader-work-orders',direct=('source','source-normalized','reader-roster',*(('character-source-context',) if chapter else ())),workers=('studio/source_normalization.py',),exact_parents={'data':2,'story-source':1,**({'chapter-source-record':1} if chapter else {})},guards=('series-research-continuity',) if chapter else ())
    if native:
        r('reader-commitment-documents','intake',{'data':2},mode='source',many=True)
        r('reader-reveal-documents','intake',{'data':2},mode='source',many=True)
        r('reader-commitment-set','intake','reader-commitment-set',direct=('reader-work-orders','reader-commitment-documents'),workers=('studio/reader_commit_reveal.py',),exact_parents={'reader-work-orders':1,'data':2})
        r('reader-reveal-set','intake','reader-reveal-set',direct=('reader-commitment-set','reader-reveal-documents','reader-first','reader-second'),workers=('studio/reader_commit_reveal.py',),exact_parents={'reader-commitment-set':1,'data':4})
        r('reader-reveal-register','intake','reader-reveal-register',direct=('reader-reveal-set',),workers=('studio/reader_commit_reveal.py',),exact_parents={'reader-reveal-set':1})
        r('reader-reveal-comparison','intake','reader-reveal-comparison',direct=('reader-reveal-set',),workers=('studio/reader_commit_reveal.py',),exact_parents={'reader-reveal-set':1})
    # Native profiles require the real independent durable two-phase ceremony;
    # the supplied legacy profile retains its separate sealed raw register.
    for i in ('reader-first','reader-second','reader-review','reader-attestations',*(('reader-register',) if not native else ())):
        r(i,'intake','data',mode='supplied')
    reader_extra=('reader-review','reader-attestations',*(('reader-work-orders','reader-reveal-set','reader-reveal-register','reader-reveal-comparison') if native else ('reader-register',)))
    reader_kinds={'data':5 if native else 6,'story-source':1,**({'reader-work-orders':1,'reader-reveal-set':1,'reader-reveal-register':1,'reader-reveal-comparison':1} if native else {})}
    r('reading-comparison','planning','story-reading',direct=('source','source-normalized','reader-first','reader-second',*reader_extra),workers=('studio/source_normalization.py',),exact_parents=reader_kinds)
    r('renderer-profile-intent','render','data',mode='source',optional=True)
    r('renderer-profile-recommendation','render','renderer-profile-recommendation',direct=('source-normalized','reading-comparison','plan','renderer-profile-intent'),mode='diagnostic',optional=True,workers=('studio/renderer_profile_advice.py',),exact_parents={'story-source':1,'story-reading':1,'plan-2':1,'data':1})
    r('department-work-profile','planning','data',mode='source',optional=True)
    r('department-work-roster','planning','department-work-roster',direct=('source-normalized','reading-comparison','plan','department-work-profile'),mode='diagnostic',optional=True,workers=('studio/department_work_roster_record.py',),exact_parents={'story-source':1,'story-reading':1,'plan-2':1,'data':1})
    if not chapter:r('typed-scene-department-roster','planning','department-work-roster',direct=('typed-story-scene-join','department-work-profile'),mode='diagnostic',optional=True,workers=('studio/department_work_roster_record.py',),exact_parents={'typed-story-scene-join':1,'data':1})
    if not chapter:r('typed-story-scene-jobs','planning','typed-story-scene-jobs',direct=('typed-story-scene-assembly',),mode='diagnostic',optional=True,workers=('plan/story_scene_jobs_record.py',),exact_parents={'typed-story-scene-assembly':1})
    if not chapter:r('typed-story-scene-join','planning','typed-story-scene-join',direct=('typed-story-scene-jobs',),mode='diagnostic',optional=True,workers=('plan/story_scene_join_record.py',),exact_parents={'typed-story-scene-jobs':1})
    if not chapter:r('typed-story-scene-assembly','planning','typed-story-scene-assembly',direct=('source-normalized','reading-comparison'),mode='diagnostic',optional=True,workers=('plan/story_scene_record.py',),exact_parents={'story-source':1,'story-reading':1})
    # Actual approved plan is compiled directly from source/reader evidence.
    source_plan_roles=('source','reader-first','reader-second',*reader_extra,'source-normalized','reading-comparison',*(('character-source-context','series-research') if chapter else ()),*(('series-research-continuity',) if chapter else ()))
    plan_kinds={**reader_kinds,'story-reading':1,**({'chapter-source-record':1,'series-research':1,'series-research-continuity':1} if chapter else {})}
    if audio_mode=='spoken':
        r('original-plan','planning','plan-2',direct=source_plan_roles,workers=('studio/source_normalization.py',),exact_parents=plan_kinds)
        r('plan','planning','plan-2',direct=(*source_plan_roles,'reviewed-narration-timing'),guards=('approved-chapter-coverage',) if chapter else (),workers=('narration/reviewed_coordinator.py',),exact_parents={**plan_kinds,'reviewed-narration-timing':1})
    else:r('plan','planning','plan-2',direct=source_plan_roles,workers=('studio/source_normalization.py',),exact_parents=plan_kinds)
    if chapter:
        r('approved-chapter-coverage','planning','approved-chapter-coverage',direct=('source','character-source-context','series-research','original-plan' if audio_mode=='spoken' else 'plan','series-research-continuity'),workers=('series/approved_chapter_coverage.py',))
        if not native:r('coverage','planning','coverage',anc=('plan','chapter-panels'))
        if native:r('chapter-coverage','planning','chapter-coverage',direct=('source','character-source-context','series-research','original-plan' if audio_mode=='spoken' else 'plan'),mode='diagnostic',workers=('series/chapter_coverage_record.py',),exact_parents={'data':1,'chapter-source-record':1,'series-research':1,'plan-2':1})
    mouth_source=()
    if native and audio_mode=='spoken':
        from finish import mouth_source_requirements as MSR
        mouth_source=(r('mouth-source-requirements','planning',MSR.KIND,direct=('plan','audio-intent','narration'),workers=(MSR.WORKER,),exact_parents={'plan-2':1,'audio-intent':1,'narration':1}),)
    if character_mode=='native-generated':sheets,rigs,arts,packs=NC.build(r,source_mode,cast,mouth_source=mouth_source)
    elif character_mode=='native-reuse':sheets,rigs,arts,packs=NC.build_reuse(r,source_mode,cast,mouth_source=mouth_source)
    else:
        sheets=[];rigs=[];arts=[];packs=[]
        for a in cast:
            sh=r('character-sheet@'+a,'character-design','character-sheet',mode='supplied');sheets.append(sh)
            sk=r('skeleton@'+a,'character-design','skeleton',direct=(sh,),workers=('studio/project_factory.py','character/skeleton.py'));rigs.append(sk)
            ar=r('articulation@'+a,'character-design','articulation',direct=(sh,sk),workers=('studio/project_factory.py','character/articulation.py'));arts.append(ar)
            cat=r('asset-catalog@'+a,'character-design','asset-catalog',direct=(sh,sk),workers=('assets/pack_gate.py','studio/project_factory.py'))
            packs.append(r('asset-pack@'+a,'character-design','asset-pack',direct=(sh,sk,cat),workers=('assets/pack.py','assets/pack_gate.py')))
    native_rig_roles=(*sheets,*arts) if native else ()
    reuse_anc=tuple('character-reuse-proof@'+a for a in cast) if character_mode=='native-reuse' else ()
    if native:
        for role in ('adaptive-kit','adaptive-rig-bindings','adaptive-prop-geometry'):
            r(role,'layout','data',mode='source')
        r('adaptive-calibration','layout','data',mode='source',many=True)
        r('adaptive-geometry-claims','layout','adaptive-geometry-claims-generated',direct=('plan','source-normalized','adaptive-kit','adaptive-rig-bindings','adaptive-prop-geometry','adaptive-calibration'),workers=('motion/layout_input_claims.py',))
        r('metric-source-work-order','layout','metric-source-work-order',direct=('plan','source-normalized','character-source-context'),workers=('motion/layout_requirements_record.py',))
        r('metric-source-candidate','layout','metric-source-candidate',direct=('metric-source-work-order','plan','source-normalized','character-source-context','adaptive-kit','adaptive-rig-bindings','adaptive-prop-geometry','adaptive-geometry-claims','adaptive-calibration','design-work-orders',*('design-adoption@'+a for a in cast),*rigs),guards=tuple(arts),workers=('motion/layout_requirements_record.py',))
        r('adaptive-geometry-review','layout','adaptive-geometry-review',direct=('plan','source-normalized','character-source-context','adaptive-kit','adaptive-rig-bindings','adaptive-prop-geometry','adaptive-geometry-claims','adaptive-calibration','design-work-orders',*('design-adoption@'+a for a in cast),*rigs),guards=tuple(arts),workers=('motion/layout_approved.py',))
        r('approved-adaptive-constraints','layout','approved-adaptive-constraints',direct=('adaptive-geometry-review','plan',*rigs),guards=tuple(arts),workers=('motion/layout_approved.py',))
        r('layout','layout','metric-layout',direct=('approved-adaptive-constraints','plan',*rigs),guards=(*arts,'metric-source-candidate'),anc=(*arts,*reuse_anc),workers=('motion/layout_approved.py',))
    else:r('layout','layout','metric-layout',direct=('plan',*rigs),anc=(*arts,*reuse_anc),workers=('motion/layout.py','studio/project_factory.py'))
    if native:
        r('native-segment-model','motion','data',mode='supplied')
        r('swept-world-source-documents','world','data',mode='source',many=True,optional=True)
        r('swept-body-source-documents','world','data',mode='source',many=True,optional=True)
        r('swept-bearing-source-documents','world','data',mode='source',many=True,optional=True)
        r('terminal-phase-author','motion','data',mode='source',optional=True)
        r('terminal-anchor-author','motion','data',mode='source',optional=True)
        r('terminal-role-selection','motion','data',mode='source',optional=True)
        r('terminal-diagnostic-stage','layout',{'stage':1,'report':1},direct=('plan','layout'),mode='diagnostic',optional=True,workers=('motion/worker.py',))
        r('terminal-route-proposal','motion','terminal-route-proposal',direct=('plan','layout','terminal-diagnostic-stage','native-segment-model','terminal-phase-author','terminal-anchor-author','terminal-role-selection',*rigs),mode='diagnostic',optional=True,workers=('motion/terminal_route.py',),exact_parents={'plan-2':1,'metric-layout':1,'stage':1,'data':4,'skeleton':len(rigs)})
        r('terminal-route-proof','motion','terminal-route-proof',direct=('plan','layout','terminal-diagnostic-stage','native-segment-model','terminal-phase-author','terminal-anchor-author','terminal-role-selection','terminal-route-proposal',*rigs),mode='diagnostic',optional=True,workers=('motion/terminal_route.py',),exact_parents={'plan-2':1,'metric-layout':1,'stage':1,'data':4,'skeleton':len(rigs),'terminal-route-proposal':1})
        r('prop-force-calibration-inputs','world','data',mode='source',many=True,optional=True)
        r('prop-force-work-order','world','report',direct=('plan','stage',*rigs),mode='diagnostic',optional=True,workers=('world/prop_calibration.py',))
        r('grounded-jump-calibration','layout','data',mode='source',many=True,optional=True)
        r('grounded-jump-calibration-review','layout','grounded-jump-calibration-review',direct=('plan','layout',*rigs,'grounded-jump-calibration'),guards=tuple(arts),optional=True,workers=('motion/grounded_jump_authority.py',))
        r('grounded-jump-source-authority','layout','grounded-jump-source-authority',direct=('plan','layout',*rigs,'grounded-jump-calibration','grounded-jump-calibration-review'),guards=tuple(arts),optional=True,workers=('motion/grounded_jump_authority.py',))
        r('grounded-jump-force-work-order','motion','grounded-jump-force-work-order',direct=('plan','layout','stage','grounded-jump-source-authority',*rigs),guards=tuple(arts),optional=True,workers=('motion/grounded_jump_force.py',))
        r('grounded-jump-force-source','motion','data',mode='source',many=True,optional=True)
        r('grounded-jump-force-calibration-review','motion','grounded-jump-force-calibration-review',direct=('grounded-jump-force-work-order','grounded-jump-force-source'),optional=True,workers=('motion/grounded_jump_force.py',))
        r('grounded-turn-proof','motion','grounded-turn-proof',direct=('plan','layout','stage','motion','native-segment-model',*rigs),mode='diagnostic',optional=True,workers=('motion/grounded_turn_record.py',),exact_parents={'plan-2':1,'metric-layout':1,'stage':1,'motion':1,'data':1,'skeleton':len(rigs)})
        r('hand-wave-proof','motion','hand-wave-proof',direct=('plan','layout','stage','motion','native-segment-model',*rigs),mode='diagnostic',optional=True,workers=('motion/hand_wave_record.py',),exact_parents={'plan-2':1,'metric-layout':1,'stage':1,'motion':1,'data':1,'skeleton':len(rigs)})
        r('standing-bow-proof','motion','standing-bow-proof',direct=('plan','layout','stage','motion','native-segment-model',*rigs),mode='diagnostic',optional=True,workers=('motion/standing_bow_record.py',),exact_parents={'plan-2':1,'metric-layout':1,'stage':1,'motion':1,'data':1,'skeleton':len(rigs)})
        r('hand-point-proof','motion','hand-point-proof',direct=('plan','layout','stage','motion','native-segment-model',*rigs),mode='diagnostic',optional=True,workers=('motion/hand_point_record.py',),exact_parents={'plan-2':1,'metric-layout':1,'stage':1,'motion':1,'data':1,'skeleton':len(rigs)})
        r('passive-support-proof','motion','passive-support-proof',direct=('plan','layout','stage','motion','native-segment-model',*rigs),mode='diagnostic',optional=True,workers=('motion/passive_support_record.py',),exact_parents={'plan-2':1,'metric-layout':1,'stage':1,'motion':1,'data':1,'skeleton':len(rigs)})
        r('elevated-step-proof','motion','elevated-step-proof',direct=('plan','layout','stage','motion','native-segment-model',*rigs),mode='diagnostic',optional=True,workers=('motion/elevated_step_record.py',),exact_parents={'plan-2':1,'metric-layout':1,'stage':1,'motion':1,'data':1,'skeleton':len(rigs)})
        r('elevated-step-force-work-order','motion','elevated-step-force-work-order',direct=('plan','layout','stage','motion','native-segment-model','elevated-step-proof',*rigs),mode='diagnostic',optional=True,workers=('motion/elevated_step_force_work.py',),exact_parents={'plan-2':1,'metric-layout':1,'stage':1,'motion':1,'data':1,'skeleton':len(rigs),'elevated-step-proof':1})
        # The current seat bearing cycle is a draft numerical lane only.
        # Separate stage/motion avoid any production artifact inheriting a
        # diagnostic source proof. Single exact scene rig required by solver.
        seat_roles=('plan','layout','seat-diagnostic-stage','seat-diagnostic-motion','native-segment-model',*rigs)
        r('seat-diagnostic-stage','layout',{'stage':1,'report':1},direct=('plan','layout'),mode='diagnostic',optional=True,workers=('motion/worker.py',),exact_parents={'plan-2':1,'metric-layout':1})
        r('seat-diagnostic-motion','motion',{'motion':1,'report':1},direct=('plan','layout','seat-diagnostic-stage','native-segment-model',*rigs),mode='diagnostic',optional=True,workers=('motion/worker.py',),exact_parents={'plan-2':1,'metric-layout':1,'stage':1,'data':1,'skeleton':1})
        seat_counts={'plan-2':1,'metric-layout':1,'stage':1,'motion':1,'data':1,'skeleton':1}
        r('seat-cycle-proof','motion','seat-cycle-proof',direct=seat_roles,mode='diagnostic',optional=True,workers=('motion/seat_cycle_record.py',),exact_parents=seat_counts)
        r('seat-cycle-force-work-order','motion','seat-cycle-force-work-order',direct=(*seat_roles,'seat-cycle-proof'),mode='diagnostic',optional=True,workers=('motion/seat_cycle_force_work.py',),exact_parents={**seat_counts,'seat-cycle-proof':1})

        # A calibrated turn is conditional on an actual selected native turn,
        # never a prerequisite of the stage or motion producer itself.
        from motion import grounded_turn_force_authority as GTRF
        r(GTRF.WORK,'motion',GTRF.WORK,direct=('plan','layout','stage','motion','native-segment-model',*rigs),guards=tuple(arts),optional=True,workers=(GTRF.WORKER,),exact_parents={'plan-2':1,'metric-layout':1,'stage':1,'motion':1,'data':1,'skeleton':len(rigs)})
        r('grounded-turn-force-source-documents','motion','data',mode='source',many=True,optional=True)
        r(GTRF.REVIEW,'motion',GTRF.REVIEW,direct=(GTRF.WORK,'grounded-turn-force-source-documents'),optional=True,workers=(GTRF.WORKER,))
        r(GTRF.KIND,'motion',GTRF.KIND,direct=('motion',GTRF.WORK,GTRF.REVIEW),optional=True,workers=(GTRF.WORKER,),exact_parents={'motion':1,GTRF.WORK:1,GTRF.REVIEW:1})
        r(GTRF.DIAG_WORK,'motion',GTRF.DIAG_WORK,direct=('plan','layout','stage','motion','native-segment-model','grounded-turn-proof',*rigs),mode='diagnostic',optional=True,workers=(GTRF.WORKER,),exact_parents={'plan-2':1,'metric-layout':1,'stage':1,'motion':1,'data':1,'grounded-turn-proof':1,'skeleton':len(rigs)})

        r('grounded-jump-force-diagnosis','motion','grounded-jump-force-diagnosis',direct=('motion','grounded-jump-force-work-order','grounded-jump-force-calibration-review','grounded-jump-force-model-proof'),mode='diagnostic',optional=True,workers=('motion/grounded_jump_force_diagnostics.py',))
        r('grounded-jump-force-model-proof','motion','grounded-jump-force-model-proof',direct=('motion','grounded-jump-force-work-order','grounded-jump-force-calibration-review'),mode='diagnostic',optional=True,workers=('motion/grounded_jump_force.py',))
        r('stage','layout','stage',direct=('plan','layout','grounded-jump-source-authority'),workers=('motion/approved_native.py',))
        r('motion','motion','motion',direct=('plan','layout','stage',*rigs,*native_rig_roles,'native-segment-model'),guards=('prop-force-calibration-inputs','swept-body-source-documents','swept-world-source-documents','swept-bearing-source-documents'),anc=(*arts,*reuse_anc),workers=('motion/approved_native.py',))
        r('camera','camera','camera',direct=('plan','stage','motion',*rigs),guards=(*arts,GTRF.KIND),workers=('motion/approved_native.py',))
    else:
        r('stage','layout','stage',direct=('plan','layout'),workers=('motion/worker.py',))
        r('motion','motion','motion',direct=('plan','layout','stage',*rigs,*native_rig_roles),anc=(*arts,*reuse_anc),workers=('motion/worker.py',))
        r('camera','camera','camera',direct=('plan','stage','motion'),workers=('motion/worker.py',))
    # Source proof ledgers are many: world, wind, background, materials. Each
    # actual typed source gate verifies its own exact ledger, not this count.
    if native:
        r('world-source-review-inputs','world','data',mode='source',many=True)
        r('world-source-evidence','world','world-source-evidence',direct=('source-normalized','reading-comparison','plan','stage'),anc=('world-source-review-inputs',),many=True,workers=('world/source_proof.py',))
        r('world-directive-source','world','data',mode='source')
        r('world-directive-review-packet','world','data',mode='source')
        r('world-directive-support','world','data',mode='source',many=True,optional=True)
        r('world-directive-evidence','world','world-source-evidence',direct=('source-normalized','reading-comparison','plan','stage','motion','world-directive-source','world-directive-review-packet','world-directive-support'),guards=(GTRF.KIND,),workers=('world/source_proof.py',))
        r('world-directives','world','world-directives',direct=('plan','stage','motion','world-directive-source','world-directive-evidence'),guards=('approved-continuity-compile',),workers=('world/approved_world_directives.py',))
    else:
        r('world-source-evidence','world','world-source-evidence',anc=('plan','stage'),many=True)
        r('world-directives','world','world-directives',direct=('plan','stage'),any_=('world-source-evidence',),workers=('studio/project_factory.py','world/plan_world.py'))
    r('world-compile','world','world-compile',direct=('plan','stage','motion','world-directives'),workers=('world/approved_world_compile.py',) if native else ('world/plan_world.py',))
    r('actor-plan','world','actor-state-plan',direct=('plan','stage','motion','world-directives') if native else ('plan','stage','world-directives'),workers=('world/approved_world_compile.py',) if native else ('world/plan_world.py','studio/project_factory.py'))
    r('actor-visibility','world','actor-visibility',direct=('motion','camera',*rigs),guards=tuple(arts) if native else (),workers=('world/visibility_worker.py',))
    r('actor-tracks','world','actor-state-tracks',direct=('plan','stage','motion','actor-plan','actor-visibility'),workers=('world/track_worker.py',))
    r('air-roster','world','air-roster',direct=('plan','stage','motion','world-directives') if native else ('plan','stage','world-directives'),workers=('world/approved_world_compile.py',) if native else ('world/plan_world.py','studio/project_factory.py'))
    r('air-spec','world','air-spec',direct=('plan','stage','motion','world-directives','air-roster') if native else ('plan','stage','world-directives','air-roster'),workers=('world/approved_world_compile.py',) if native else ('world/plan_world.py','studio/project_factory.py'))
    r('air-tracks','world','air-tracks',direct=('motion','stage','air-spec','air-roster','air-model-calibration') if native else ('motion','stage','air-spec','air-roster'),workers=('world/track_worker.py',))
    r('prop-continuity','world','prop-continuity',direct=('plan','stage','motion','camera','actor-plan','actor-tracks','actor-visibility','air-roster','air-spec','air-tracks'),mode='diagnostic',optional=True,workers=('world/record_worker.py',))
    r('prop-production-review','world','data',mode='source')
    r('prop-production-measurements','world','data',mode='source',many=True,optional=True)
    r('prop-continuity-production','world','prop-continuity-production',direct=('plan','stage','motion','camera','actor-plan','actor-tracks','actor-visibility','air-roster','air-spec','air-tracks','world-directives','prop-production-review'),workers=('world/prop_production.py',))
    r('source-state-effects','world','source-state-effects',direct=('source-normalized','reading-comparison','plan','stage','motion','actor-plan','actor-tracks','actor-visibility','air-roster','air-spec','air-tracks'),mode='diagnostic',workers=('world/source_state_effects.py',))
    if native:
        r('source-continuity-requirements','world','source-continuity-requirements',direct=('plan',),guards=('approved-chapter-coverage',) if chapter else (),workers=('world/continuity_record.py',))
        r('approved-source-continuity','world','approved-source-continuity',direct=('plan','source-continuity-requirements'),workers=('world/continuity_record.py',))
        r('source-continuity','world','source-continuity',direct=('plan',),guards=('source-continuity-requirements',),mode='diagnostic',optional=True,workers=('world/continuity_record.py',))
        r('continuity-author-source','world','data',mode='source')
        r('continuity-author-review','world','data',mode='source')
        r('approved-continuity-authoring','world','approved-continuity-authoring',direct=('plan','stage','approved-source-continuity','continuity-author-source'),guards=('continuity-author-review',),workers=('world/continuity_record.py',))
        r('approved-continuity-compile','world','approved-continuity-compile',direct=('plan','stage','motion','approved-source-continuity','approved-continuity-authoring'),guards=(GTRF.KIND,),workers=('world/approved_continuity_compile.py',))
        r('continuity-authoring','world','continuity-authoring',direct=('plan','stage','source-continuity','continuity-author-source'),guards=('continuity-author-review',),mode='diagnostic',optional=True,workers=('world/continuity_record.py',))
        r('continuity-compile','world','continuity-world-compile',direct=('plan','stage','motion','source-continuity','continuity-authoring'),mode='diagnostic',optional=True,workers=('world/continuity_record.py',))
        r('native-continuity-proof','world','native-continuity-proof',direct=('plan','stage','motion','camera','source-continuity','continuity-authoring','continuity-compile','actor-plan','actor-tracks','actor-visibility','air-roster','air-spec','air-tracks','source-state-effects','prop-continuity',*rigs),guards=tuple(arts),mode='diagnostic',optional=True,workers=('world/continuity_record.py',))
    if native:r('approved-native-state-join','world','approved-native-state-join',direct=('source-normalized','reading-comparison','plan','stage','motion','camera','approved-source-continuity','approved-continuity-compile','world-compile','world-directives','actor-plan','actor-tracks','actor-visibility','air-roster','air-spec','air-tracks','air-model-calibration','prop-continuity-production',*rigs),workers=('world/approved_native_state_join.py',))
    r('wind-authoring-source','world','data',mode='source')
    if native:
        r('wind-transition-review-packet','world','data',mode='source')
        r('wind-transition-support','world','data',mode='source',many=True,optional=True)
        r('wind-transition-evidence','world','world-source-evidence',direct=('source-normalized','reading-comparison','plan','stage','motion','wind-authoring-source','wind-transition-review-packet','wind-transition-support'),guards=(GTRF.KIND,),workers=('world/source_proof.py',))
        wind_inputs=('motion','air-spec','wind-authoring-source','wind-transition-evidence')
        r('wind-source','world','wind-source',direct=wind_inputs,workers=('world/approved_wind.py',))
        r('wind-contract','world','wind-contract',direct=(*wind_inputs,'wind-source'),workers=('world/approved_wind.py',))
        r('wind-pin','world','wind-pin',direct=(*wind_inputs,'wind-source','wind-contract'),workers=('world/approved_wind.py',))
        r('air-model-calibration-request','world','air-model-calibration-request',direct=('motion','stage','air-spec','air-roster','wind-source','wind-contract','wind-pin'),workers=('world/air_model_qualification.py',))
        r('air-model-review-packet','world','data',mode='source')
        r('air-model-material-reference','world','data',mode='source',many=True,optional=True)
        r('air-model-field-reference','world','data',mode='source')
        r('air-model-calibration','world','air-model-calibration',direct=('air-model-calibration-request','air-model-review-packet','air-model-material-reference','air-model-field-reference'),workers=('world/air_model_qualification.py',))
        r('wind-field','world','wind-field',direct=(*wind_inputs,'air-tracks','wind-source','wind-contract','wind-pin'),workers=('world/approved_wind.py',))
    else:
        wind_inputs=('motion','air-spec','wind-authoring-source')
        r('wind-source','world','wind-source',direct=wind_inputs,workers=('world/wind_worker.py',))
        r('wind-contract','world','wind-contract',direct=(*wind_inputs,'wind-source'),workers=('world/wind_worker.py',))
        r('wind-pin','world','wind-pin',direct=(*wind_inputs,'wind-source','wind-contract'),workers=('world/wind_worker.py',))
        r('wind-field','world','wind-field',direct=(*wind_inputs,'air-tracks','wind-source','wind-contract','wind-pin'),any_=('world-source-evidence',),workers=('world/wind_worker.py',))
    if native:
        r('aperture-authoring-source','world','data',mode='source',optional=True)
        r('aperture-housing-evidence','world','data',mode='source',optional=True)
        r('aperture-material-reference','world','data',mode='source',optional=True)
        r('aperture-kinematic-review','world','aperture-kinematic-review',direct=('source-normalized','reading-comparison','plan','layout','aperture-authoring-source','aperture-housing-evidence','aperture-material-reference'),optional=True,workers=('world/native_aperture.py',))
        r('aperture-source-authority','world','aperture-source-authority',direct=('aperture-kinematic-review',),optional=True,workers=('world/native_aperture.py',))
        r('native-aperture-state','world','native-aperture-state',direct=('aperture-source-authority',),optional=True,workers=('world/native_aperture.py',))
        r('aperture-handle-authoring','motion','data',mode='source',optional=True)
        r('aperture-joint-bridge-author','motion','data',mode='source',optional=True)
        r('aperture-joint-bridge-candidate','motion','aperture-joint-bridge-candidate',direct=('aperture-ready-arm-candidate','aperture-joint-bridge-author'),mode='diagnostic',optional=True,workers=('motion/aperture_joint_bridge.py',),exact_parents={'aperture-ready-arm-candidate':1,'data':1})
        r('aperture-ready-arm-author','motion','data',mode='source',optional=True)
        r('aperture-ready-arm-candidate','motion','aperture-ready-arm-candidate',direct=('aperture-stance-candidate','aperture-ready-arm-author'),mode='diagnostic',optional=True,workers=('motion/aperture_ready_arm.py',),exact_parents={'aperture-stance-candidate':1,'data':1})
        r('aperture-stance-bounds','motion','data',mode='source',optional=True)
        r('aperture-stance-candidate','motion','aperture-stance-candidate',direct=('native-aperture-state','source-normalized','reading-comparison','plan','layout','aperture-handle-authoring','aperture-stance-bounds',*rigs),mode='diagnostic',optional=True,workers=('motion/aperture_stance.py',))
        r('coupled-aperture-candidate','motion','coupled-aperture-candidate',direct=('native-aperture-state','source-normalized','reading-comparison','plan','layout','aperture-handle-authoring',*rigs),mode='diagnostic',optional=True,workers=('motion/coupled_aperture.py',))
        r('aperture-motion-candidate','motion','aperture-motion-candidate',direct=('native-aperture-state','plan','layout',*rigs),mode='diagnostic',optional=True,workers=('motion/aperture_adapter.py',))
        r('aperture-work','world','aperture-work',direct=('source-normalized','reading-comparison','plan','layout','aperture-authoring-source'),mode='diagnostic',optional=True,workers=('world/aperture_work.py',))
    r('ambient-response-request','world','data',mode='source',optional=True)
    r('source-ambient-response','world','source-ambient-response',direct=('source-normalized','reading-comparison','plan','motion','air-spec','air-tracks','wind-source','wind-contract','wind-pin','ambient-response-request'),mode='diagnostic',optional=True,workers=('world/source_ambient_response.py',))
    weather=('source-normalized','reading-comparison','plan','motion','wind-source','wind-contract','wind-pin','wind-field')
    r('precipitation-author-source','world','data',mode='source',optional=True)
    if native:
        r('precipitation-model-request','world','precipitation-model-request',direct=(*weather,'stage','air-tracks','air-model-calibration','precipitation-author-source',*rigs),optional=True,workers=('world/precipitation_model_qualification.py',))
        r('precipitation-model-reference','world','data',mode='source',optional=True)
        r('precipitation-model-review-packet','world','data',mode='source',optional=True)
        r('precipitation-model-qualification','world','precipitation-model-qualification',direct=('precipitation-model-request','precipitation-model-reference','precipitation-model-review-packet'),optional=True,workers=('world/precipitation_model_qualification.py',))
    r('precipitation-authoring','world','precipitation-authoring',direct=('precipitation-author-source','source-normalized','reading-comparison','plan'),mode='diagnostic',optional=True,workers=('world/precipitation_coordinator.py',))
    r('precipitation-spec','world','precipitation-spec',direct=(*weather,'precipitation-authoring'),mode='diagnostic',optional=True,workers=('world/precipitation_coordinator.py',))
    r('precipitation-tracks','world','precipitation-tracks',direct=(*weather,'precipitation-spec'),mode='diagnostic',optional=True,workers=('world/precipitation_coordinator.py',))
    r('precipitation-exposure','world','precipitation-exposure',direct=(*weather,'precipitation-spec','precipitation-tracks','stage',*rigs),mode='diagnostic',optional=True,workers=('world/precipitation_coordinator.py',))
    r('precipitation-contact-budget','world','precipitation-contact-budget',direct=(*weather,'precipitation-spec','precipitation-tracks','precipitation-exposure','stage',*rigs),mode='diagnostic',optional=True,workers=('world/precipitation_contact.py',))
    r('weather-source-state-evidence','world','source-state-effects',direct=('source-normalized','reading-comparison','plan','precipitation-tracks','precipitation-exposure'),workers=('world/record_worker.py',),mode='diagnostic',optional=True)
    if native and not chapter:
        from studio import typed_audio_intent as TAI
        r(TAI.INTENT,'sound',TAI.INTENT,mode='source')
        r(TAI.KIND,'sound',TAI.KIND,direct=(TAI.INTENT,'department-work-profile','source'),
          workers=(TAI.WORKER,),exact_parents={TAI.INTENT:1,'data':2})
    else:r('audio-intent','sound','audio-intent',workers=('studio/project_factory.py',))
    if native:
        r('source-performance-requirements','planning','source-performance-requirements',direct=('plan','source-normalized','reading-comparison','audio-intent'),workers=('motion/source_performance.py',),exact_parents={'plan-2':1,'story-source':1,'story-reading':1,'audio-intent':1})
        r('source-reaction-scope','world','source-reaction-scope',direct=('plan','source-normalized','reading-comparison','audio-intent','source-performance-requirements','stage','motion','actor-plan','actor-tracks','actor-visibility',*rigs),workers=('world/source_reaction_scope.py',),exact_parents={**dict.fromkeys(('plan-2','story-source','story-reading','audio-intent','source-performance-requirements','stage','motion','actor-state-plan','actor-state-tracks','actor-visibility'),1),'skeleton':len(rigs)})
        r('source-performance-treatment','motion','source-performance-treatment',direct=('plan','source-normalized','reading-comparison','audio-intent','source-performance-requirements','stage','motion'),mode='diagnostic',optional=True,workers=('motion/source_performance.py',),exact_parents={'plan-2':1,'story-source':1,'story-reading':1,'audio-intent':1,'source-performance-requirements':1,'stage':1,'motion':1})
    narr=()
    if audio_mode=='spoken':
        for i in ('narration-text','narration-audio','narration-words','narration-scope','narration-plan'):r(i,'sound','narration-source-audio' if i=='narration-audio' else 'data',mode='source')
        narr=('narration-text','narration-audio','narration-words','narration-scope','narration-plan')
        r('narration','sound','narration',direct=narr,workers=('narration/reviewed_coordinator.py',),exact_parents={'narration-source-audio':1,'data':4})
        r('reviewed-narration-timing','planning','reviewed-narration-timing',direct=('narration','original-plan','source-normalized','reading-comparison',*narr),guards=('approved-chapter-coverage',) if chapter else (),workers=('narration/reviewed_coordinator.py',),exact_parents={'narration':1,'plan-2':1,'story-source':1,'story-reading':1,'narration-source-audio':1,'data':4})
        narr=('narration',*narr)
    r('shots','planning','shot-plan',direct=('plan','stage','motion','audio-intent',*narr),guards=(GTRF.KIND,) if native else (),workers=('finish/shot_plan.py',))
    r('exposure','animation','xsheet',direct=('motion','shots','plan') if native else ('motion','shots'),workers=('finish/xsheet.py','finish/native_picture_record.py') if native else ('finish/xsheet.py',))
    r('picture','compositing','picture-plan',direct=('motion','camera','exposure',*rigs),guards=tuple(arts) if native else (),workers=('finish/layerplan.py','finish/native_picture_record.py') if native else ('finish/layerplan.py',))
    if native:
        r('precipitation-retention-reference','effects','data',mode='source',optional=True)
        r('precipitation-retention-review','effects','data',mode='source',optional=True)
        r('precipitation-retention-model','effects','precipitation-retention-model',direct=('precipitation-model-qualification','precipitation-retention-reference','precipitation-retention-review'),mode='diagnostic',optional=True,workers=('world/precipitation_retention.py',))
    if native:r('qualified-precipitation-work','effects','qualified-precipitation-work',direct=('precipitation-model-qualification','guides','picture'),mode='diagnostic',optional=True,workers=('finish/qualified_precipitation_work.py',))
    r('guides','layout','native-guide-numerical-record' if native else 'native-guides',direct=('stage','motion','camera','exposure','picture',*rigs),guards=tuple(arts) if native else (),workers=('finish/native_guide_worker.py',) if native else ('finish/native_guides.py',))
    # Distinct current numerical guide type cannot grant visual authority.
    # Native production requires both physical and held-drawing private preview
    # alignment evidence at every requested rate, before any cel production.
    preview_accepts=[]
    if native:
        backend=r('preview-backend','layout','native-preview-backend',mode='source')
        ocap=r('preview-observer-capability','visual-qc','native-preview-observer-capability',mode='source')
        for f in rates:
            for pose in ('physical','drawing'):
                t=f'@{f}:{pose}';req=r('preview-request'+t,'layout','data',mode='source')
                p=r('preview-technical-plan'+t,'layout','native-preview-technical-plan',direct=('guides',req,backend),rate=f,workers=('motion/preview_technical.py',))
                er=r('preview-render-execution'+t,'layout','native-preview-render-execution',direct=(p,backend),rate=f,workers=('motion/preview_execution.py',))
                rb=[]
                for name,kind in (('rgba','native-preview-rgba'),('labels','native-preview-label-map'),('depth','native-preview-depth-map'),('joints','native-preview-joint-readback')):
                    rb.append(r('preview-'+name+t,'layout',kind,direct=(p,er),rate=f,many=True,workers=('motion/preview_execution.py',)))
                al=r('preview-alignment'+t,'visual-qc','native-preview-alignment',direct=(p,er),any_=tuple(rb),many=True,rate=f,workers=('motion/preview_technical.py',),exact_parents={'native-preview-technical-plan':1,'native-preview-render-execution':1,**{kind:1 for kind in ('native-preview-rgba','native-preview-label-map','native-preview-depth-map','native-preview-joint-readback')}})
                # The image-only visual branch must never select Blender label, depth, joint or alignment roles.
                vj=r('preview-visual-job'+t,'visual-qc','native-preview-visual-job',direct=('guides',p,ocap),any_=(rb[0],),many=True,rate=f,workers=('motion/preview_visual.py',),exact_parents={'native-guide-numerical-record':1,'native-preview-technical-plan':1,'native-preview-rgba':1,'native-preview-observer-capability':1})
                vo=r('preview-visual-observation'+t,'visual-qc','native-preview-visual-observation',direct=(ocap,),any_=(vj,rb[0]),many=True,rate=f,workers=('motion/preview_visual.py',),exact_parents={'native-preview-visual-job':1,'native-preview-rgba':1,'native-preview-observer-capability':1})
                vv=r('preview-visual-judgement'+t,'visual-qc','native-preview-visual-judgement',direct=('guides',p,ocap),any_=(vj,vo,rb[0]),many=True,rate=f,workers=('motion/preview_visual.py',),exact_parents={'native-preview-visual-job':1,'native-preview-visual-observation':1,'native-guide-numerical-record':1,'native-preview-technical-plan':1,'native-preview-rgba':1,'native-preview-observer-capability':1})
                preview_accepts.append(r('preview-acceptance'+t,'visual-qc','native-preview-acceptance',direct=(p,al,vv),rate=f,workers=('motion/preview_technical.py',)))
    else:
        # Diagnostic side branch: must not become an upstream production input.
        for f in rates:
            p=r(f'preview-plan@{f}','layout','native-preview-plan',direct=('guides',),mode='diagnostic',rate=f,workers=('motion/blender_preview_worker.py',))
            rr=r(f'preview-raw-receipt@{f}','layout','report',direct=(p,),mode='diagnostic',rate=f,workers=('motion/blender_preview_worker.py','motion/preview_proof.py'))
            er=r(f'preview-execution@{f}','layout','report',direct=(p,rr),mode='diagnostic',rate=f,workers=('motion/preview_proof.py',))
            v=r(f'preview-frames@{f}','layout','native-preview-frame',direct=(p,rr),many=True,mode='diagnostic',rate=f)
            r(f'preview-proof@{f}','visual-qc','native-preview-proof',direct=(p,rr,er,v),mode='diagnostic',rate=f,workers=('motion/preview_proof.py',))
    r('painter-model','drawing','data',mode='supplied')
    # Numeric diagnostic cel-job-set/cel-candidate/cel-return-set cannot be
    # production roles. Dispatch/terminal/billing/settlement each has its
    # own immutable current stage; downstream responses never gate upstream.
    r('cel-jobs','drawing','production-cel-job-set',direct=('motion','camera','exposure','picture','shots','painter-model',*packs),anc=('guides','actor-visibility'),guards=tuple(preview_accepts),workers=('finish/production_cel_worker.py',))
    # Typed provider tools are *not* raw painter model metadata. The current
    # historical record gate checks bounded bytes; there is no actual tool
    # acquisition or enrollment worker in this structural inventory.
    tool=tuple(r('art-'+k,'drawing',k) for k in ('provider-executable','provider-config','provider-command','provider-model'))
    source_roles=('motion','camera','exposure','picture','shots','painter-model',*packs)
    r('art-provider-request','drawing','provider-request',direct=('cel-jobs',*source_roles,*tool),many=True)
    r('art-executor-attestation','drawing','provider-executor-attestation',any_anc=('art-provider-request',),many=True)
    att=tuple(r('art-'+k,'drawing',k,many=True) for k in ('provider-auth-attestation','provider-billing-attestation','provider-quota-attestation'))
    r('art-studio-readiness','drawing','studio-readiness',any_anc=('art-executor-attestation',),many=True)
    r('art-budget','drawing','provider-budget',any_=('art-provider-request',),many=True,exact_parents={'provider-request':1})
    r('art-preflight','drawing','provider-preflight',any_=('art-provider-request',*att),many=True,exact_parents={'provider-request':1,'provider-auth-attestation':1,'provider-billing-attestation':1,'provider-quota-attestation':1})
    r('art-readiness','drawing','provider-readiness',any_=('art-provider-request','art-studio-readiness'),many=True,exact_parents={'provider-request':1,'studio-readiness':1})
    # Initial immutable guard ledger; historical rows/charge evidence remain
    # independently validated by the actual signed document gate.
    r('art-ledger','drawing','provider-ledger',any_=('art-provider-request','art-budget'),many=True)
    guards=('art-provider-request','art-budget','art-preflight','art-readiness','art-ledger')
    guard_kinds={k:1 for k in ('production-cel-job-set','provider-request','provider-budget','provider-preflight','provider-readiness','provider-ledger')}
    r('art-authorization','drawing','art-execution-authorization',direct=('cel-jobs',),any_=guards,any_anc=('art-executor-attestation',),many=True,workers=('finish/art_execution.py',),exact_parents=guard_kinds)
    r('art-started','drawing','provider-process-start-attestation',any_=('art-authorization','art-executor-attestation'),many=True,workers=('studio/art_executor_runtime.py',))
    r('art-terminal-content','drawing','provider-terminal-delivery-evidence',direct=('cel-jobs',),any_=('art-authorization',),any_anc=('art-started',),many=True,exact_parents={'art-execution-authorization':1,'production-cel-job-set':1})
    r('art-terminal','drawing','provider-terminal-attestation',any_=('art-authorization','art-terminal-content'),any_anc=('art-started',),many=True,exact_parents={'art-execution-authorization':1,'provider-terminal-delivery-evidence':1})
    r('art-billing-record','drawing','provider-billing-record',any_=('art-authorization',),many=True,exact_parents={'art-execution-authorization':1})
    r('art-billing-source','drawing','provider-charge-source',any_=('art-authorization','art-provider-request','art-billing-record'),many=True,exact_parents={'art-execution-authorization':1,'provider-request':1,'provider-billing-record':1})
    r('art-charge','drawing','provider-charge-attestation',any_=('art-authorization','art-terminal','art-billing-source'),many=True,exact_parents={'art-execution-authorization':1,'provider-terminal-attestation':1,'provider-charge-source':1})
    r('art-settlement','drawing','provider-settlement-attestation',any_=('art-authorization','art-terminal','art-charge','art-terminal-content'),many=True,exact_parents={'art-execution-authorization':1,'provider-terminal-attestation':1,'provider-charge-attestation':1,'provider-terminal-delivery-evidence':1})
    raw_direct=('art-authorization','art-terminal-content','art-terminal','art-charge','art-settlement')
    raw_kinds={'production-cel-job-set':1,'art-execution-authorization':1,'provider-terminal-delivery-evidence':1,'provider-terminal-attestation':1,'provider-charge-attestation':1,'provider-settlement-attestation':1}
    r('cel-raw','drawing','production-art-raw',direct=('cel-jobs',),any_=raw_direct,many=True,exact_parents=raw_kinds,workers=('finish/production_cel_delivery.py',))
    r('cel-delivery','drawing','production-cel-delivery',direct=('cel-jobs',),any_=(*raw_direct,'cel-raw'),many=True,workers=('finish/production_cel_delivery.py',))
    r('cel-observer-capability','drawing','native-cel-observer-capability',mode='supplied')
    r('cel-observed','drawing','native-cel-picture-observation',direct=('cel-jobs','cel-observer-capability'),any_=('cel-delivery','cel-raw'),many=True,exact_parents={'production-cel-job-set':1,'production-cel-delivery':1,'production-art-raw':1,'native-cel-observer-capability':1},workers=('finish/cel_independent_observer.py',))
    r('cel-painted','drawing','production-cel',direct=('cel-jobs',),any_=('cel-delivery','cel-observed'),many=True,exact_parents={'production-cel-job-set':1,'production-cel-delivery':1,'native-cel-picture-observation':1},workers=('finish/production_cel_delivery.py',))
    # Not every story requires a transparent sentinel. If there are any,
    # actual production return gate demands exact complete derived job roster.
    r('cel-transparent','drawing','production-cel',direct=('cel-jobs',),many=True,optional=True,exact_parents={'production-cel-job-set':1},workers=('finish/production_cel_delivery.py',))
    r('cel-sequence','drawing','native-cel-sequence-observation',direct=('cel-jobs','cel-painted','cel-transparent','cel-observed'),workers=('finish/cel_independent_observer.py',))
    r('cel-returns','drawing','production-cel-return-set',direct=('cel-jobs','cel-painted','cel-transparent','cel-sequence'),workers=('finish/production_cel_worker.py',))
    if native:
        from studio import native_environment_contract as NEC
        NEC.build(r,source_mode,tool,supplied=supplied_env)
        if prop_mode:Q['environment-props']=replace(Q['environment-props'],optional=False)
    else:
        r('background-layout','background','background-layout',direct=('motion','camera','picture'),any_=('world-source-evidence',),anc=('world-directives',),workers=('world/background_contracts.py','studio/project_factory.py'))
        # Actual plate catalog includes typed exact approved plate asset parents.
        # Current migration gates on legacy plate artifacts therefore remain held.
        r('background-plates','background','plate',direct=('background-layout','motion','camera','picture'),many=True)
        r('background-catalog','background','background-plate-catalog',direct=('background-layout','background-plates','motion','camera','picture'),workers=('world/background_contracts.py',))
    if native:
        common_bg=('background-layout','background-catalog','motion','camera','picture','environment-art-work-orders')
        r('background-requests','background','background-requests',direct=common_bg,workers=('world/native_background_coverage.py',))
        r('background-observation','visual-qc','background-observation',direct=(*common_bg,'background-requests'),anc=('background-plates',),workers=('world/native_background_coverage.py',))
    else:
        r('background-requests','background','background-requests',direct=('background-layout','background-catalog','motion','camera','picture'),workers=('world/background_gate.py','world/background_plan.py'))
        r('background-observation','visual-qc','background-observation',direct=('background-requests',),anc=('background-plates','background-layout'),workers=('finish/background_observation.py',))
        r('background-projection','background','background-projection-preflight',direct=('background-requests','background-observation'),mode='diagnostic',workers=('finish/background_projection_preflight.py',))
    r('sound-plan','sound','sound-plan',direct=('motion','shots',*rigs,'wind-source','wind-contract','wind-pin','wind-field'),guards=tuple(arts) if native else (),workers=('finish/soundplan.py',))
    native_sound=('source-normalized','reading-comparison','plan','stage','motion','shots','audio-intent','sound-plan','wind-source','wind-contract','wind-pin','wind-field',*rigs)
    # Advisory source/acoustic work-order coverage only. Neither mode may
    # consume this held draft as approval or substitute it for cue rights.
    r('sound-editorial','sound','sound-editorial',direct=native_sound,mode='diagnostic',optional=True,workers=('finish/sound_editorial.py',))
    if sound_mode=='local-sfx':
        r('local-sfx-sources','sound','local-sfx-source',mode='supplied',many=True,optional=True)
        r('local-sfx-rights-documents','sound','data',mode='source',many=True,optional=True)
        r('local-sfx-procurement-inventory','sound','data',mode='source',optional=True)
        r('sound-delivery-credit-work','sound','sound-delivery-credit-work',direct=(*native_sound,'local-sfx-sources','local-sfx-rights-documents'),mode='diagnostic',optional=True,workers=('finish/sound_delivery_credit.py',))
        if audio_mode=='spoken':r('local-sfx-duck-intent','sound','local-sfx-duck-intent',direct=(*native_sound,'local-sfx-rights-documents','local-sfx-sources'),mode='diagnostic',optional=True,workers=('finish/local_sfx_ducking.py',))
        r('sound-procurement','sound','sound-procurement-draft',direct=(*native_sound,'local-sfx-sources','local-sfx-rights-documents','local-sfx-procurement-inventory'),mode='diagnostic',optional=True,workers=('finish/sound_coordinator.py',))
        # Late exact signed manifest request + independent semantic decisions
        # on the current sound-plan, not output-dependent raw review roots.
        # Procurement is an advisory side branch, never production ancestry.
        r('reviewed-sfx-binding','sound','reviewed-sfx-binding',direct=(*native_sound,'local-sfx-rights-documents','local-sfx-sources'),workers=('finish/reviewed_sound.py',))
        r('local-sfx-mix-plan','sound','local-sfx-mix-plan',direct=('reviewed-sfx-binding',),workers=('finish/local_sfx_mix.py',),exact_parents={'reviewed-sfx-binding':1})
        r('sound-worker','sound',{'local-sfx-stem-pcm':3,'local-sfx-stem-report':1},direct=('local-sfx-mix-plan',),workers=('finish/local_sfx_package.py',))
        r('sound-master','sound','local-sfx-master',direct=('sound-worker','local-sfx-mix-plan'),workers=('finish/local_sfx_package.py',))
    else:
        r('sound-worker','sound',{'sound-worker-pcm':3,'sound-worker-report':1,'soundtrack':1},direct=(*native_sound,*narr),guards=tuple(arts) if native else (),workers=('finish/sound_coordinator.py',))
        r('sound-master','sound','sound-master',direct=('sound-worker','sound-plan','motion','shots','audio-intent',*narr),workers=('finish/sound_coordinator.py',))
    # Current render request schema has motion/camera/xsheet/picture/design
    # roles. Actual source cel/background ancestry is REQUIRED, but the typed
    # binding gap is reported separately below. Never pretend ancestry proves
    # that renderer actually consumed the pixels.
    if native:r('native-obligation-intent','quality','native-obligation-intent',direct=('plan','motion','exposure','picture','sound-plan'),workers=('studio/native_obligation_intent.py',),exact_parents={'plan-2':1,'motion':1,'xsheet':1,'picture-plan':1,'sound-plan':1})
    if native:r('actor-perception-envelope','world','actor-perception-envelope',direct=('plan','source-normalized','reading-comparison','audio-intent','source-performance-requirements','stage','motion',*rigs),mode='diagnostic',optional=True,workers=('world/actor_perception.py',))
    if native:r('world-geometry-author','world','data',mode='source',optional=True)
    if native:r('finite-fracture-author','world','data',mode='source',optional=True)
    if native:r('finite-fracture-candidate','world','finite-fracture-candidate',direct=('source-normalized','reading-comparison','plan','layout','finite-fracture-author'),mode='diagnostic',optional=True,workers=('world/finite_fracture.py',),exact_parents={'story-source':1,'story-reading':1,'plan-2':1,'metric-layout':1,'data':1})
    if native:r('world-geometry-role-candidate','world','world-geometry-role-candidate',direct=('stage','motion','background-layout','world-geometry-author'),mode='diagnostic',optional=True,workers=('world/geometry_roles.py',),exact_parents={'stage':1,'motion':1,'background-layout':1,'data':1})
    if native:r('finite-world-occlusion-candidate','world','finite-world-occlusion-candidate',direct=('background-layout','motion','camera','picture','environment-art-work-orders'),any_=('world-geometry-role-candidate',),mode='diagnostic',optional=True,workers=('world/finite_occlusion.py',),exact_parents={'background-layout':1,'motion':1,'camera':1,'picture-plan':1,'environment-art-work-orders':1})
    r('render-request','render','renderrequest',direct=('motion','camera','exposure','picture',*packs),anc=('actor-tracks','air-tracks',*( () if native else ('cel-returns','background-observation'))),guards=('prop-continuity-production',*(('cel-returns','background-observation','approved-native-state-join','native-obligation-intent','source-performance-requirements','source-reaction-scope') if native else ()),*(('approved-chapter-coverage',) if chapter else ())),workers=('render/request_production.py',))
    if native:
        r('prop-render-work','render','prop-render-work',direct=('render-request','background-layout','prop-continuity-production','stage','actor-tracks','environment-props'),workers=('render/prop_render_work.py',))
        r('prop-layer-scope','render','prop-layer-scope',direct=('render-request','prop-render-work'),workers=('render/prop_layer_scope.py',))
        r('prop-raster-request-set','render','prop-raster-request-set',direct=('render-request','prop-render-work','prop-layer-scope'),workers=('render/prop_raster_requests.py',))
    # Current NRP gate exists, but worker/materializer have no ordinary
    # output-registration route. The roster is diagnostic, never a production
    # raster ancestor; exact selected RPV source pairs remain the authority.
    if native and render_mode!='optical':
        raw_bg=('source','source-normalized') if source_mode=='typed-text' else ()
        scoped_bg=('chapter-panels','chapter-source-archives') if source_mode=='chapter-package' else ()
        r('native-environment-surface-package','background','environment-surface-package',direct=('render-request','background-layout','background-catalog',*raw_bg),any_=(*scoped_bg,'environment-props'),workers=('render/native_environment_package.py',),optional=not supplied_env)
    r('native-raster-plan','compositing','native-raster-plan',direct=('render-request','cel-jobs','cel-returns','background-catalog'),mode='diagnostic',workers=('render/native_raster_plan.py',))
    r('actor-raster','compositing','bloodshot-raster',direct=('render-request','cel-returns'),any_=('cel-painted',),many=True,exact_parents={'renderrequest':1,'production-cel':1,'production-cel-return-set':1},workers=('render/native_raster_worker.py',))
    r('background-raster','compositing','bloodshot-raster',direct=('render-request','background-catalog'),any_=() if supplied_env else ('background-plates',),anc=('background-plates','supplied-background-donor-plate') if supplied_env else (),many=True,exact_parents={'renderrequest':1,'plate':1,'background-plate-catalog':1},workers=('render/native_raster_worker.py',))
    r('transparent-raster','compositing','bloodshot-raster',direct=('render-request','cel-returns'),any_=('cel-transparent',),many=True,optional=True,exact_parents={'renderrequest':1,'production-cel':1,'production-cel-return-set':1},workers=('render/native_raster_worker.py',))
    # Shadow/effect proof not built yet; any declared auxiliary raster is
    # held until independently source-bound. Actual native layer gate decides
    # whether optional effect layers are owed, never this static inventory.
    r('ordinary-auxiliary-design','compositing','ordinary-auxiliary-design',mode='supplied',many=True,optional=True)
    r('ordinary-auxiliary-recipe','compositing','ordinary-auxiliary-recipe',direct=('render-request','plan','stage','world-directives','air-roster','air-spec','air-tracks','wind-field'),any_=('ordinary-auxiliary-design',),many=True,optional=True,workers=('render/ordinary_auxiliary.py',))
    r('ordinary-auxiliary-paint','compositing','ordinary-auxiliary-paint',direct=('render-request',),any_=('ordinary-auxiliary-recipe',),many=True,optional=True,workers=('render/ordinary_auxiliary.py',))
    r('effect-raster','compositing','bloodshot-raster',direct=('render-request',),any_=('ordinary-auxiliary-recipe','ordinary-auxiliary-paint'),anc=('world-directives','air-tracks'),many=True,optional=True,exact_parents={'renderrequest':1,'ordinary-auxiliary-recipe':1,'ordinary-auxiliary-paint':1},workers=('render/native_raster_worker.py',))
    if prop_mode:
        r('ordinary-prop-raster','compositing','prop-layer-rgba',direct=('render-request','prop-raster-request-set'),any_=('environment-props',),many=True,workers=('render/ordinary_prop_raster.py',),exact_parents={'renderrequest':1,'prop-raster-request-set':1,'environment-prop-rgba':1})
        r('ordinary-prop-ledger','compositing','ordinary-prop-ledger',direct=('render-request','prop-raster-request-set','actor-raster','background-raster','transparent-raster','effect-raster','ordinary-prop-raster'),workers=('render/ordinary_prop_ledger.py',))
    if prop_mode:
        r('renderer-executable','render','bloodshot-executable',mode='supplied')
        r('renderer-runtime-observation','render','bloodshot-runtime-observation',mode='supplied')
        r('native-observer-capability','visual-qc','native-render-observer-capability',mode='supplied')
        r('ordinary-prop-scene','render','ordinary-prop-scene',direct=('render-request','prop-raster-request-set','ordinary-prop-ledger'),workers=('render/ordinary_prop_proof.py',))
        r('ordinary-prop-backend','render','ordinary-prop-backend',direct=('render-request','prop-raster-request-set','ordinary-prop-ledger','ordinary-prop-scene','renderer-executable','renderer-runtime-observation'),workers=('render/ordinary_prop_runtime.py',))
        r('ordinary-prop-render-candidate','render','ordinary-prop-render-candidate',direct=('render-request','prop-raster-request-set','ordinary-prop-ledger','ordinary-prop-scene','ordinary-prop-backend'),workers=('render/ordinary_prop_runtime.py',))
        r('ordinary-prop-render-readback','visual-qc','ordinary-prop-render-readback',direct=('render-request','prop-raster-request-set','ordinary-prop-ledger','ordinary-prop-scene','ordinary-prop-render-candidate','native-observer-capability'),workers=('render/ordinary_prop_proof.py',))
        r('native-prop-contact-force-proof','world','native-prop-contact-force-proof',direct=('plan','stage','motion','actor-tracks','prop-continuity-production'),workers=('world/native_prop_contact_force.py',),exact_parents={'plan-2':1,'stage':1,'motion':1,'actor-state-tracks':1,'prop-continuity-production':1})
        r('ordinary-prop-amodal-capability','visual-qc','ordinary-prop-amodal-capability',mode='supplied', )
        r('ordinary-prop-amodal-job','visual-qc','ordinary-prop-amodal-job',direct=('render-request','prop-raster-request-set','ordinary-prop-render-candidate','ordinary-prop-render-readback'),any_=('environment-props',*(('chapter-panels',) if chapter else ())),many=True,workers=('render/ordinary_prop_amodal.py',))
        r('ordinary-prop-amodal-acquisition','visual-qc','ordinary-prop-amodal-acquisition',direct=('ordinary-prop-amodal-capability',),any_=('ordinary-prop-amodal-job',),many=True,workers=('render/ordinary_prop_amodal.py',),exact_parents={'ordinary-prop-amodal-job':1,'ordinary-prop-amodal-capability':1})
        r('ordinary-prop-amodal-proof','visual-qc','ordinary-prop-amodal-proof',any_=('ordinary-prop-amodal-job','ordinary-prop-amodal-acquisition'),many=True,workers=('render/ordinary_prop_amodal.py',),exact_parents={'ordinary-prop-amodal-job':1,'ordinary-prop-amodal-acquisition':1})
        r('ordinary-prop-amodal-complete','visual-qc','ordinary-prop-amodal-complete',direct=('ordinary-prop-render-candidate','prop-raster-request-set','ordinary-prop-amodal-proof','native-prop-contact-force-proof'),workers=('render/ordinary_prop_amodal.py',))
        prop_scene=('render-request','motion','camera','picture','ordinary-prop-ledger','prop-raster-request-set','ordinary-prop-render-candidate','ordinary-prop-amodal-complete')
        r('ordinary-prop-scene-frame-acquisition','visual-qc','ordinary-prop-scene-frame-acquisition',direct=(*prop_scene,'native-observer-capability'),many=True,workers=('render/ordinary_prop_scene_bridge.py',))
        for kind in ('ordinary-prop-scene-visible-mask','ordinary-prop-scene-amodal-job'):
            r(kind,'visual-qc',kind,direct=('ordinary-prop-render-candidate',),any_=('ordinary-prop-scene-frame-acquisition',),many=True,optional=kind=='ordinary-prop-scene-amodal-job',workers=('render/ordinary_prop_scene_media.py',),exact_parents={'ordinary-prop-render-candidate':1,'ordinary-prop-scene-frame-acquisition':1})
        r('ordinary-prop-scene-amodal-mask','visual-qc','ordinary-prop-scene-amodal-mask',direct=('ordinary-prop-render-candidate',),any_=('ordinary-prop-scene-frame-acquisition',),anc=('ordinary-prop-amodal-complete',),many=True,workers=('render/ordinary_prop_scene_media.py',))
        r('ordinary-prop-scene-empty-plate','visual-qc','ordinary-prop-scene-empty-plate',direct=('ordinary-prop-render-candidate','background-catalog'),any_=('ordinary-prop-scene-frame-acquisition','background-plates'),many=True,workers=('render/ordinary_prop_scene_media.py',),exact_parents={'ordinary-prop-render-candidate':1,'ordinary-prop-scene-frame-acquisition':1,'plate':1,'background-plate-catalog':1})
        r('ordinary-prop-scene-frame-proof','visual-qc','ordinary-prop-scene-frame-proof',direct=prop_scene,any_=('ordinary-prop-scene-frame-acquisition','ordinary-prop-scene-visible-mask','ordinary-prop-scene-amodal-mask','ordinary-prop-scene-empty-plate'),many=True,workers=('render/ordinary_prop_scene_bridge.py',))
        clips=[]
        for f in RATES:
            clips.append(r(f'ordinary-prop-visual-video@{f}','render','ordinary-prop-visual-video',direct=('ordinary-prop-render-candidate','motion','shots','ordinary-prop-amodal-complete'),rate=f,workers=('film/ordinary_prop_visual_video.py',),exact_parents={'ordinary-prop-render-candidate':1,'motion':1,'shot-plan':1,'ordinary-prop-amodal-complete':1}))
        if audio_mode=='spoken':
            from finish import mouth_calibration as CL
            r('mouth-calibration','visual-qc',CL.KIND,many=True,optional=True,workers=(CL.WORKER,),exact_parents={'asset-pack':1,'approved-multiview-asset-pack':1,'multiview-component-catalog':1,'component-materialized':1})
        prop_actors=('ordinary-prop-render-candidate','ordinary-prop-amodal-complete','plan','stage','motion','camera','picture','audio-intent',*(('narration',) if audio_mode=='spoken' else ()))
        r('ordinary-prop-actor-frame-semantics','visual-qc','ordinary-prop-actor-frame-semantics',direct=(*prop_actors,*packs,*rigs),any_=('ordinary-prop-scene-frame-proof',),many=True,workers=('render/ordinary_prop_actor_semantics.py',))
        r('ordinary-prop-actor-sequence-semantics','visual-qc','ordinary-prop-actor-sequence-semantics',direct=(*prop_actors,'ordinary-prop-actor-frame-semantics'),workers=('render/ordinary_prop_actor_semantics.py',))
        r('ordinary-prop-visual-story-jobs','visual-qc','ordinary-prop-visual-story-jobs',direct=(*prop_scene,'ordinary-prop-scene-frame-proof',*clips,'plan','shots'),guards=('ordinary-prop-actor-sequence-semantics',),workers=('render/ordinary_prop_visual_story_review.py',))
        r('ordinary-prop-visual-story-review','visual-qc','ordinary-prop-visual-story-review',direct=('ordinary-prop-visual-story-jobs','ordinary-prop-render-candidate'),workers=('render/ordinary_prop_visual_story_review.py',),exact_parents={'ordinary-prop-visual-story-jobs':1,'ordinary-prop-render-candidate':1})
        r('ordinary-prop-rendered','visual-qc','ordinary-prop-rendered',direct=(*prop_scene,'ordinary-prop-scene-frame-proof',*clips),guards=('ordinary-prop-actor-sequence-semantics','ordinary-prop-visual-story-review'),workers=('render/ordinary_prop_scene_bridge.py',))
    if not prop_mode:r('layer-ledger','compositing','bloodshotlayers',direct=('render-request','actor-raster','background-raster','transparent-raster','effect-raster'),workers=('render/native_raster_worker.py',))
    if prop_mode:
        from film import ordinary_prop_master as PM,ordinary_prop_playback as PB
        if supplied_env:
            from world import supplied_background_frame_proof as SBFP
            r(SBFP.KIND,'visual-qc',SBFP.KIND,direct=('render-request','background-requests','background-observation','background-catalog','native-environment-surface-package','layer-ledger','render-candidate','observed-render','optical-occlusion'),workers=(SBFP.WORKER,))
        for f in rates:
            parents=('motion','shots','render-request','ordinary-prop-render-candidate','ordinary-prop-rendered',f'ordinary-prop-visual-video@{f}','sound-plan','sound-worker','sound-master')
            k={v:1 for v in dict(PM.VISUAL_ROLES,**(PM.LOCAL if sound_mode=='local-sfx' else PM.PROCEDURAL)).values()}
            mi=r(f'{PM.INTENT}@{f}','final',PM.INTENT,direct=parents,rate=f,workers=(PM.WORKER,),exact_parents=k)
            ma=r(f'{PM.MASTER}@{f}','final',PM.MASTER,direct=(*parents,mi),rate=f,workers=(PM.WORKER,),exact_parents={**k,PM.INTENT:1})
            md=r(f'{PM.DECODED}@{f}','final',PM.DECODED,direct=(*parents,mi,ma),rate=f,workers=(PM.WORKER,),exact_parents={**k,PM.INTENT:1,PM.MASTER:1})
            jp=(*('plan','audio-intent','sound-plan','motion','shots','sound-master','ordinary-prop-rendered','ordinary-prop-visual-story-review'),mi,ma,md,*(('narration',) if audio_mode=='spoken' else ()))
            pk={v:1 for v in PB.BASE.values()};pk[PM.LOCAL['sound_master'] if sound_mode=='local-sfx' else PM.PROCEDURAL['sound_master']]=1
            if audio_mode=='spoken':pk['narration']=1
            jobs=r(f'{PB.JOB}@{f}','final',PB.JOB,direct=jp,rate=f,workers=(PB.WORKER,),exact_parents=pk)
            review=r(f'{PB.REVIEW}@{f}','final',PB.REVIEW,direct=(jobs,ma,md),rate=f,workers=(PB.WORKER,),exact_parents={PB.JOB:1,PM.MASTER:1,PM.DECODED:1})
            r(f'{PB.OWNER_JOB}@{f}','final',PB.OWNER_JOB,direct=(review,jobs,ma,md),rate=f,workers=(PB.WORKER,),exact_parents={PB.REVIEW:1,PB.JOB:1,PM.MASTER:1,PM.DECODED:1})
    # Backend contract carries exact signed independent isolation and owner
    # permission, not arbitrary executable path or provider tool. The backend
    # is an exact mandatory guard, not a source raster/selected candidate role.
    if render_mode=='optical':OPT.add(r,rates,sound_mode,native=native,source_mode=source_mode,packs=packs,rigs=rigs,audio_mode=audio_mode,supplied_env=supplied_env)
    elif render_mode=='bloodshot':
        OPT.add_metric_roles(r,native=native,source_mode=source_mode,optional=not supplied_env,package_role='native-environment-surface-package' if native else 'optical-environment-package',include_package=not native,packs=packs)
        OPT.add_light_roles(r,native=native,optional=True,package_role='native-environment-surface-package' if native else 'optical-environment-package')
        r('renderer-executable','render','bloodshot-executable',mode='supplied')
        r('renderer-runtime-observation','render','bloodshot-runtime-observation',mode='supplied')
        r('renderer-backend','render','bloodshot-backend',direct=('render-request','layer-ledger','renderer-executable','renderer-runtime-observation'),workers=('render/isolated_backend.py',),exact_parents={'renderrequest':1,'bloodshotlayers':1,'bloodshot-executable':1,'bloodshot-runtime-observation':1})
        r('render-candidate','render','bloodshot-render-candidate',direct=('render-request','layer-ledger'),guards=('renderer-backend',),workers=('render/candidate_coordinator.py',),exact_parents={'renderrequest':1,'bloodshotlayers':1})
        videos=[]
        for f in rates:
            videos.append(r(f'visual-video@{f}','render','video',direct=('render-candidate','motion','shots'),rate=f,workers=('film/visual_video.py',)))
        r('native-observer-capability','visual-qc','native-render-observer-capability',mode='supplied')
        r('native-visible-acquisition','visual-qc','native-render-visible-acquisition',direct=('render-candidate','motion','camera','picture','layer-ledger','native-observer-capability'),many=True,workers=('render/native_render_acquisition.py',))
        r('native-frame-observation','visual-qc','native-render-frame-observation',direct=('render-candidate','motion','camera','picture','layer-ledger'),any_=('native-visible-acquisition','native-observed-mask','native-amodal-mask','native-observed-empty-plate'),many=True,workers=('render/native_render_acquisition.py',))
        r('native-observed-mask','visual-qc','native-render-visible-mask',direct=('render-candidate',),any_=('native-visible-acquisition',),many=True,optional=True,workers=('render/native_render_media_worker.py',),exact_parents={'bloodshot-render-candidate':1,'native-render-visible-acquisition':1})
        r('native-amodal-job','visual-qc','native-render-amodal-job',direct=('render-candidate','motion','camera','picture','layer-ledger'),any_=('native-visible-acquisition',),many=True,optional=True,workers=('render/native_render_media_worker.py',),exact_parents={'bloodshot-render-candidate':1,'motion':1,'camera':1,'picture-plan':1,'bloodshotlayers':1,'native-render-visible-acquisition':1})
        r('native-amodal-mask','visual-qc','native-render-amodal-mask',direct=('render-candidate',),any_=('native-amodal-job',),many=True,optional=True,workers=('render/native_render_media_worker.py',),exact_parents={'bloodshot-render-candidate':1,'native-render-amodal-job':1})
        r('native-observed-empty-plate','visual-qc','native-render-empty-plate',direct=('render-candidate','layer-ledger','motion','camera','picture','background-catalog'),any_=() if supplied_env else ('background-plates',),anc=('background-plates','supplied-background-donor-plate') if supplied_env else (),many=True,optional=False,workers=('render/native_render_media_worker.py',),exact_parents={'bloodshot-render-candidate':1,'bloodshotlayers':1,'motion':1,'camera':1,'picture-plan':1,'background-plate-catalog':1,'plate':1})
        # Actual final mouth evidence is downstream of rendered frame observation.
        # Never promote speech/performance draft prerequisites or require future
        # final pictures before producing them. Narrator-only has zero diegetic
        # mouth obligations; the coverage gate still checks authentic source mode.
        mouth_guards=()
        if native and audio_mode=='spoken':
            from finish import mouth_frame_proof as MF,mouth_coverage as MC,mouth_calibration as CL
            # Genuine C2/C3 acquisition remains explicitly held; no fabricated
            # generic mouth/nearest view or automatic candidate owner approval.
            r('mouth-calibration','visual-qc',CL.KIND,many=True,optional=True,workers=(CL.WORKER,),
                exact_parents={'asset-pack':1,'approved-multiview-asset-pack':1,'multiview-component-catalog':1,'component-materialized':1})
            r('mouth-frame-proof','visual-qc',MF.KIND,direct=('plan','stage','motion','audio-intent','narration','camera'),any_=('native-frame-observation','mouth-calibration'),many=True,optional=True,workers=(MF.WORKER,),exact_parents={k:1 for k in MF.ROLE})
            r('mouth-coverage','visual-qc',MC.KIND,direct=('plan','stage','motion','audio-intent','narration','render-candidate'),any_=('mouth-frame-proof',),workers=(MC.WORKER,))
            mouth_guards=('mouth-coverage',)
        face_hand_guards=()
        if native:
            from finish import face_hand_proof as FH,face_hand_coverage as FC
            r('face-hand-frame-proof','visual-qc',FH.KIND,direct=('plan','stage','motion','camera','picture',*packs,*rigs),any_=('native-frame-observation',),many=True,workers=(FH.WORKER,),exact_parents={**{k:1 for k in FH.BASE},'asset-pack':len(cast),'skeleton':len(cast)})
            r('face-hand-coverage','visual-qc',FC.KIND,direct=('motion','render-candidate','face-hand-frame-proof'),workers=(FC.WORKER,))
            face_hand_guards=('face-hand-coverage',)
        r('observed-render','visual-qc','rendered',direct=('render-candidate','motion','camera','picture','layer-ledger','native-frame-observation','native-observed-mask','native-amodal-mask','native-observed-empty-plate',*videos),guards=mouth_guards+face_hand_guards,workers=('render/observed_render.py',))
        if supplied_env:
            from world import supplied_background_frame_proof as SBFP
            r(SBFP.KIND,'visual-qc',SBFP.KIND,direct=('render-request','background-requests','background-observation','background-catalog','native-environment-surface-package','layer-ledger','render-candidate','observed-render','optical-occlusion'),workers=(SBFP.WORKER,))
        for f in rates:
            parents=('motion','shots','render-request','render-candidate','observed-render','sound-plan','sound-worker','sound-master')
            # Need 9 exact roles. sound-worker contributes report+mix only, NOT
            # effects/voice/descriptor. Existing runner stage-level needs cannot
            # select those siblings; static exact parent count exposes that seam.
            k={'motion':1,'shot-plan':1,'renderrequest':1,'bloodshot-render-candidate':1,'rendered':1,'sound-plan':1}
            k.update({'local-sfx-stem-report':1,'local-sfx-master':1,'local-sfx-stem-pcm':1} if sound_mode=='local-sfx' else {'sound-worker-report':1,'sound-master':1,'sound-worker-pcm':1})
            mi=r(f'mux-intent@{f}','final','final-mux-intent',direct=parents,guards=(('supplied-background-frame-proof',) if supplied_env else ()),rate=f,workers=('film/mux_coordinator.py',),exact_parents=k)
            r(f'film@{f}','final','film',direct=(*parents,mi),guards=(('supplied-background-frame-proof',) if supplied_env else ()),rate=f,workers=('film/mux_coordinator.py',),exact_parents={**k,'final-mux-intent':1})
            r(f'semantic-review-jobs@{f}','visual-qc','semantic-review-job-set',direct=(f'film@{f}',),rate=f,mode='diagnostic',optional=True,workers=('film/semantic_jobs_record.py',),exact_parents={'film':1})
    if prop_mode:
        OPT.add_metric_roles(r,native=native,source_mode=source_mode,optional=True,package_role='native-environment-surface-package',include_package=False,packs=packs)
        OPT.add_light_roles(r,native=native,optional=True,package_role='native-environment-surface-package')
    # No invented release stage. Actual last film gates and existing
    # studio/run.py --release are the only release boundary.
    # The original tool remains selected. Its generated validation is a
    # mandatory guard, never a proxy for the authenticated tool bytes.
    from studio import provider_tool_validation as V
    tools = V.ROLES.keys() & Q.keys()
    for key,rule in list(Q.items()):
        used = tuple(k for k in rule.direct if k in tools)
        if not used:continue
        need(not tools.intersection(rule.any_direct+rule.guard_direct),'ambiguous tool scope')
        direct = tuple(k+'-input' if k in tools else k for k in rule.direct)
        proof = used if rule.kinds in ((('provider-request',1),),(('environment-art-intent-request',1),)) else ()
        if rule.kinds==(('provider-request',1),):
            from studio import provider_request_stage as PRQ
            need(not rule.workers and set(proof)==set(PRQ.profile(key).tools),'unexpected provider request scope')
            rule=replace(rule,workers=(PRQ.WORKER,))
        Q[key] = replace(rule,direct=direct,guard_direct=rule.guard_direct+proof)
    for key in sorted(tools):
        dept,kind=V.ROLES[key]
        old=Q[key]
        need(old.department==dept and old.kinds==((kind,1),) and old.mode=='production'
             and not (old.many or old.workers or old.direct or old.guard_direct or old.any_direct
                      or old.ancestors or old.any_ancestors or old.exact_parent_kinds)
             and key+'-input' not in Q,'changed canonical tool role '+key)
        original=r(key+'-input',dept,kind,mode='source',optional=old.optional)
        r(key,dept,V.KIND,direct=(original,),workers=(V.WORKER,),
          exact_parents={kind:1},optional=old.optional)
    from studio import provider_attestation as PA
    for key,rule in list(Q.items()):
        if len(rule.kinds)==1 and rule.kinds[0][0] in PA.KINDS:
            requests=PA.request_roles(key,Q)
            need(requests and rule.many and not (rule.workers or rule.direct or rule.any_direct
                 or rule.guard_direct or rule.ancestors or rule.any_ancestors or rule.exact_parent_kinds),
                 'unexpected provider observation contract')
            Q[key]=replace(rule,workers=(PA.WORKER,),per_request=requests,exact_parent_kinds=(('provider-request',1),))
    from studio import provider_position as PP
    for key,rule in list(Q.items()):
        if len(rule.kinds)==1 and rule.kinds[0][0] in PP.KINDS:
            kind,lane=PP.role(key)
            need(not rule.workers and rule.many and rule.kinds==((kind,1),) and lane in rule.any_direct,
                 'unexpected provider document contract')
            Q[key]=replace(rule,workers=(PP.WORKER,))
    from studio import provider_preflight_stage as PF
    for key,rule in list(Q.items()):
        if rule.kinds==((PF.KIND,1),):
            lane=PF.request_role(key)
            need(not rule.workers and rule.many and lane in rule.any_direct
                 and dict(rule.exact_parent_kinds)==dict.fromkeys(PF.KINDS,1),
                 'unexpected provider preflight contract')
            Q[key]=replace(rule,workers=(PF.WORKER,),per_request=(lane,))
    from studio import provider_readiness_stage as RD
    RD.bind_contract(Q)
    from studio import art_executor_runtime as RT
    RT.bind_contract(Q)
    from studio import provider_terminal_stage as PT
    PT.bind_contract(Q)
    from studio import provider_settlement_stage as PBS
    PBS.bind_contract(Q)
    # Check the canonical dependency graph itself for omissions/cycles.
    for v in Q.values():need(set(v.direct+v.ancestors+v.any_direct+v.any_ancestors+v.guard_direct+v.per_request)<=set(Q),'canonical role graph missing predecessor')
    closure(Q,{i:set(v.direct+v.ancestors+v.any_direct+v.any_ancestors+v.guard_direct+v.per_request) for i,v in Q.items()})
    return Q

def closure(nodes,edges):
    result={};active=set()
    def visit(i):
        if i in result:return result[i]
        need(i not in active,'dependency cycle at '+i);active.add(i);out=set()
        for j in edges[i]:need(j in nodes,'unknown dependency '+j);out.add(j);out.update(visit(j))
        active.remove(i);result[i]=out;return out
    try:
        for i in nodes:visit(i)
        return result
    finally:
        # Do not keep the full ancestry map alive in a recursive function cycle.
        del visit

# Non-negotiable minimum gate inventory, independent of the policy a caller
# supplies. Removing an entire gate from policy is not a legitimate completion.
GATE_FLOOR={
 'typed-directive-review-intake':{'typed-directive-review-intake'},
 'typed-air-review-intake':{'typed-air-review-intake'},
 'typed-prop-review-intake':{'typed-prop-review-intake'},
 'typed-continuity-review-intake':{'typed-continuity-review-intake'},
 'typed-scene-asset-source-authority':{'source-context'},
 'typed-scene-design-work-orders':{'source-design-work'},
 'typed-audio-intent-check':{'typed-audio-intent-check'},
 'provider-tool-validation':{'provider-tool-validation'},
 'supplied-background-source':{'supplied-background-source'},'supplied-background-adoption-request':{'supplied-background-request','supplied-background-source-review','supplied-background-source-owner'},'supplied-background-source-observation':{'supplied-background-observation','supplied-background-observed-owner'},'supplied-background-adoption':{'supplied-background-adoption'},'supplied-background-projection-request':{'supplied-projection-request','supplied-projection-model-review','supplied-projection-model-owner'},'supplied-background-projection-candidate':{'supplied-projection-candidate','supplied-projection-target-review','supplied-projection-target-owner'},'supplied-background-projection-observation':{'supplied-projection-observation'},'supplied-background-frame-proof':{'supplied-background-frame-proof'},
 'ordinary-prop-playback-jobs':{'playback-jobs','ordinary-prop-audiovisual-review'},'ordinary-prop-playback-review':{'playback-review'},'ordinary-prop-owner-review-work-order':{'owner-review-preparation'},
 'ordinary-prop-master-intent':{'prop-master-intent','ordinary-prop-master-owner'},'ordinary-prop-mixed-master':{'prop-master-candidate'},'ordinary-prop-master-decoded':{'prop-master-decoded'},
 'mouth-source-requirements':{'mouth-source-requirements'},
 'face-hand-frame-proof':{'face-hand-frame-proof'},'face-hand-coverage':{'face-hand-coverage'},
 'speech-mouth-frame-proof':{'mouth-frame-proof'},'speech-mouth-coverage':{'mouth-coverage'},'mouth-component-calibration':{'mouth-calibration','mouth-component-review'},
 **{k:{'source-record'} for k in ('provider-executable','provider-config','provider-command','provider-model')},
 **{k:{'source-record',k+'-review'} | ({'provider-attestation'} if k!='studio-readiness' else {'provider-readiness-stage'}) for k in ('provider-auth-attestation','provider-billing-attestation','provider-quota-attestation','studio-readiness')},
 **{k:{'document'} for k in ('provider-budget','provider-ledger')},
 'provider-readiness':{'document','provider-readiness-stage'},
 'provider-preflight':{'document','provider-preflight-stage'},
 'approved-native-state-join':{'native-state-join'},
 'ordinary-prop-scene-visible-mask':{'observer-delivery'},'ordinary-prop-scene-amodal-job':{'amodal-job','native-amodal-packet-review'},'ordinary-prop-scene-amodal-mask':{'independent-amodal'},'ordinary-prop-scene-empty-plate':{'plate-replay'},
 'ordinary-prop-actor-frame-semantics':{'actor-frame-semantics'},'ordinary-prop-actor-sequence-semantics':{'actor-sequence-semantics'},
 'actor-perception-envelope':{'perception-envelope'},
 'historical-environment-source-proof':{'historical-environment','historical-env-prior-owner','historical-env-prior-reviewer'},'historical-environment-candidate':{'historical-environment','historical-env-current-owner','historical-env-current-reviewer'},'historical-environment-readoption':{'historical-environment'},
 'renderer-profile-recommendation':{'renderer-advice'},
 'department-work-roster':{'department-roster'},
 'grounded-turn-proof':{'grounded-turn'},
 'elevated-step-proof':{'elevated-step','source-authority'},'elevated-step-force-work-order':{'elevated-step-force-work'},
 'seat-cycle-proof':{'seat-cycle','source-authority'},'seat-cycle-force-work-order':{'seat-cycle-force-work'},
 'grounded-turn-force-work-order':{'grounded-turn-force-work'},
 'grounded-turn-force-source-review':{'grounded-turn-force-review','grounded-turn-force-reviewer','grounded-turn-force-owner'},
 'grounded-turn-force-authority':{'grounded-turn-force-authority'},
 'grounded-turn-force-diagnostic-work-order':{'grounded-turn-force-diagnostic-work'},

 'typed-story-scene-jobs':{'typed-story-scene-jobs'},'typed-story-scene-join':{'typed-story-scene-join','typed-scene-editorial-review'},'terminal-route-proposal':{'terminal-proposal'},'terminal-route-proof':{'terminal-proof'},'finite-fracture-candidate':{'finite-fracture'},
 'world-geometry-role-candidate':{'geometry-role'},
 'finite-world-occlusion-candidate':{'finite-occlusion'},
 'ordinary-prop-visual-story-jobs':{'visual-story-jobs','ordinary-prop-whole-visual-review'},'ordinary-prop-visual-story-review':{'visual-story-review'},
 'ordinary-prop-scene-frame-acquisition':{'scene-acquisition'},'ordinary-prop-scene-frame-proof':{'scene-frame'},'ordinary-prop-rendered':{'scene-rendered'},'ordinary-prop-visual-video':{'delivered'},
 'source-performance-requirements':{'source-performance'},'source-performance-treatment':{'source-treatment'},
 'native-obligation-intent':{'native-obligations'},
 'native-prop-contact-force-proof':{'contact-force'},
 'ordinary-prop-amodal-capability':{'prop-amodal','ordinary-prop-amodal-capability-review'},'ordinary-prop-amodal-acquisition':{'prop-amodal','ordinary-prop-amodal-review'},**{k:{'prop-amodal'} for k in ('ordinary-prop-amodal-job','ordinary-prop-amodal-proof','ordinary-prop-amodal-complete')},
 'ordinary-prop-scene':{'prop-scene'},'ordinary-prop-backend':{'prop-backend','prop-isolation-review','prop-render-owner'},'ordinary-prop-render-candidate':{'prop-candidate'},'ordinary-prop-render-readback':{'prop-independent-readback'},
 'prop-layer-rgba':{'prop-raster-source'},'ordinary-prop-ledger':{'prop-layer-ledger'},
 'prop-raster-request-set':{'prop-raster-requests'},
 'aperture-joint-bridge-candidate':{'aperture-joint-bridge'},
 'aperture-ready-arm-candidate':{'aperture-ready-arm'},
 'aperture-stance-candidate':{'aperture-stance'},
 'coupled-aperture-candidate':{'coupled-aperture'},
 'aperture-kinematic-review':{'aperture-kinematic','aperture-kinematic-owner','aperture-kinematic-reviewer'},'aperture-source-authority':{'aperture-source-authority'},'native-aperture-state':{'native-aperture-state'},'aperture-motion-candidate':{'aperture-motion-candidate'},
 'aperture-work':{'aperture-work'},
 'precipitation-retention-model':{'precipitation-retention-model'},
 **{k:{'reader-protocol'} for k in ('reader-commitment-set','reader-reveal-set','reader-reveal-register','reader-reveal-comparison')},
 'approved-chapter-coverage':{'approved-chapter-coverage'},
 'chapter-source-integrity':{'source-integrity'},
 'qualified-precipitation-work':{'qualified-precipitation-work'},
 'precipitation-model-request':{'precipitation-model-request'},'precipitation-model-qualification':{'precipitation-model-qualification'},
 'precipitation-contact-budget':{'contact-budget'},
 'precipitation-authoring':{'author','source-authority'},'precipitation-spec':{'spec','source-authority'},'precipitation-tracks':{'transport','physical-execution'},'precipitation-exposure':{'exposure','physical-execution'},
 'background-projection-preflight':{'background-projection-preflight','actual-raster'},'native-raster-plan':{'native-raster-plan','materialization'},
 'plan-2':{'plan'},'character-sheet':{'character-sheet'},'skeleton':{'skeleton'},'articulation':{'articulation'},'asset-catalog':{'catalog'},'asset-pack':{'pack','visual-art'},
 'grounded-jump-force-diagnosis':{'force-diagnosis'},'grounded-jump-force-work-order':{'force-work'},'grounded-jump-force-calibration-review':{'force-calibration','grounded-jump-force-reviewer','grounded-jump-force-owner'},'grounded-jump-force-model-proof':{'force-model'},
 'grounded-jump-calibration-review':{'calibration-scope','grounded-jump-calibration-owner','grounded-jump-calibration-reviewer'},'grounded-jump-source-authority':{'source-authority'},
 'source-shadow-visibility-request':{'source-shadow-request','source-shadow-visibility-request-owner','source-shadow-visibility-request-review'},
 'optical-physical-light-request':{'physical-light-request','optical-physical-light-request-owner','optical-physical-light-request-review'},
 'environment-light-authoring-request':{'light-authoring-request','environment-light-authoring-owner','environment-light-authoring-review'},
 'source-reaction-scope':{'reaction-scope'},
 'adaptive-geometry-claims-generated':{'generated-metric-claims'},
 'metric-source-work-order':{'metric-source'},'metric-source-candidate':{'metric-source'},
 'adaptive-geometry-review':{'geometry-review','adaptive-metric-owner','adaptive-metric-source-review'},'approved-adaptive-constraints':{'approved-constraints'},'metric-layout':{'layout','review'},'stage':{'stage'},'motion':{'temporal','support','swept-body','swept-world-support','swept-world-solids','grasp','export','bound'},'camera':{'camera'},
 'world-source-evidence':{'source-evidence'},'world-directives':{'source-proof'},'world-compile':{'compile','source-proof'},'actor-state-plan':{'plan','source-proof'},'actor-visibility':{'visibility'},'actor-state-tracks':{'actors','actor-art'},
 'source-continuity-requirements':{'source-obligations'},'approved-source-continuity':{'approved-source-continuity'},'approved-continuity-authoring':{'approved-continuity-authoring','source-authority'},'approved-continuity-compile':{'approved-continuity-compile'},
 'source-continuity':{'source-continuity','native-proof'},'continuity-authoring':{'continuity-authoring','source-authority'},'continuity-world-compile':{'continuity-compile','native-visual-proof'},'native-continuity-proof':{'native-continuity-proof'},
 'source-ambient-response':{'ambient-response'},
 'air-model-calibration-request':{'air-model-request'},'air-model-calibration':{'air-model-qualification'},'air-roster':{'roster','material-proof'},'air-spec':{'spec','material-proof'},'air-tracks':{'air','physical-air'},'prop-continuity':{'prop-continuity','production'},'prop-continuity-production':{'production'},'prop-render-work':{'prop-render-work'},'prop-layer-scope':{'prop-layer-scope'},'source-state-effects':{'source-state-effects','physical-execution'},
 'wind-source':{'wind-source'},'wind-contract':{'wind-contract'},'wind-pin':{'wind-pin'},'wind-field':{'wind','physical-wind','source-proof'},
 'audio-intent':{'audio-intent'},'narration':{'narration','narration-witness'},'narration-source-audio':{'source-audio'},'reviewed-narration-timing':{'reviewed-timing'},'shot-plan':{'shots'},'xsheet':{'xsheet'},'picture-plan':{'layerplan'},
 'native-preview-observer-capability':{'preview-observer-capability','preview-observer-capability-review'},'native-preview-visual-job':{'preview-visual-job'},'native-preview-visual-observation':{'preview-visual-observation'},'native-preview-visual-judgement':{'preview-visual-judgement'},
 'native-guide-numerical-record':{'native-guides'},'native-preview-backend':{'backend-record','preview-backend-isolation'},'native-preview-technical-plan':{'preview-technical-plan','preview-technical-owner'},'native-preview-render-execution':{'actual-renderer-execution'},'native-preview-rgba':{'actual-readback'},'native-preview-label-map':{'actual-readback'},'native-preview-depth-map':{'actual-readback'},'native-preview-joint-readback':{'actual-readback'},'native-preview-alignment':{'preview-alignment'},'native-preview-acceptance':{'preview-acceptance','preview-scene-review'},
 'native-guides':{'native-guides','renderer'},'native-preview-plan':{'preview-plan','preview-render','visual'},'native-preview-frame':{'identity'},'native-preview-proof':{'proof'},
 'production-cel-job-set':{'cel-jobs'},'art-execution-authorization':{'live-authority'},'provider-request':{'source-record','provider-request-stage'},'provider-billing-record':{'source-record','provider-settlement-stage'},
 'provider-executor-attestation':{'executor-isolation','provider-readiness-stage'},'provider-process-start-attestation':{'executor-started','provider-start-stage'},'provider-terminal-delivery-evidence':{'executor-delivery-content','live-provider-content','provider-terminal-stage'},'provider-terminal-attestation':{'executor-terminal','live-executor-attestation','provider-terminal-stage'},'provider-charge-source':{'provider-charge-source','provider-settlement-stage'},'provider-charge-attestation':{'provider-art-charge','live-provider-charge','provider-settlement-stage'},'provider-settlement-attestation':{'executor-settlement','provider-settlement-stage'},
 'native-cel-observer-capability':{'cel-observer-capability','cel-observer-capability-review'},'native-cel-picture-observation':{'cel-picture-observation'},'native-cel-sequence-observation':{'cel-sequence-observation'},
 'production-art-raw':{'raw-delivery','live-delivery'},'production-cel-delivery':{'delivery','live-delivery'},'production-cel':{'visual-art'},'production-cel-return-set':{'visual-art'},
 'plate':{'plate','migration','environment-art-owner'},'environment-surface-package':{'environment-source','production-visual'},'background-layout-authoring-request':{'layout-authoring-request','layout-authoring-owner','layout-source-review'},'background-layout-authoring-result':{'layout-authoring-result'},'environment-art-intent-request':{'environment-intent-request','environment-intent-owner','environment-intent-review'},'environment-art-dispatch-intent':{'environment-intent-result'},'environment-art-work-orders':{'environment-art-jobs'},'environment-art-observation':{'environment-art-observation'},'environment-prop-rgba':{'source-art','environment-art-owner'},'background-layout':{'layout','source-proof'},'background-plate-catalog':{'catalog','visual-art'},'background-requests':{'background-plan','visual'},'background-observation':{'background-observation','production-visual'},
 'story-source':{'normalize-source'},'story-reading':{'normalize-reading'},
 'sound-delivery-credit-work':{'credit-work'},
 'local-sfx-duck-intent':{'duck-intent'},
 'sound-editorial':{'editorial','acoustic-review'},'sound-procurement-draft':{'procurement','source-asset-clearance'},'reviewed-sfx-binding':{'reviewed-binding'},'local-sfx-mix-plan':{'mix-intent'},'local-sfx-source':{'source','source-rights','source-listening','rights-listening'},'local-sfx-stem-pcm':{'pcm'},'local-sfx-stem-report':{'package','listening'},'local-sfx-master':{'master'},
 'sound-plan':{'soundplan'},'sound-worker-pcm':{'sound-worker-pcm'},'sound-worker-report':{'sound-worker-report','listening'},'sound-master':{'sound-master'},'soundtrack':{'soundtrack'},
 'renderrequest':{'request','render'},'bloodshot-executable':{'source-record'},'bloodshot-runtime-observation':{'runtime-qualification'},'bloodshot-backend':{'backend','bloodshot-isolation','bloodshot-execute'},'bloodshot-raster':{'bloodshot-raster','raster-source-evidence'},'bloodshotlayers':{'bloodshot-pixels','bloodshot-art','raster-provenance'},'bloodshot-render-candidate':{'bloodshot-render-worker','render-proof','render-raster-provenance','isolated-execution'},
 'ordinary-auxiliary-design':{'ordinary-auxiliary-design'},'ordinary-auxiliary-recipe':{'ordinary-auxiliary-recipe','ordinary-auxiliary-authority','ordinary-auxiliary-design-review'},'ordinary-auxiliary-paint':{'ordinary-auxiliary-paint','ordinary-auxiliary-art-review'},
 'video':{'delivered'},'rendered':{'rendered'},'native-render-observer-capability':{'native-render-capability','native-render-capability-review'},'native-render-visible-acquisition':{'native-visible-acquisition'},'native-render-frame-observation':{'independent-observation'},'native-render-visible-mask':{'observer-delivery'},'native-render-amodal-job':{'amodal-work-order','native-amodal-packet-review'},'native-render-amodal-mask':{'independent-amodal'},'native-render-empty-plate':{'plate-replay'},'final-mux-intent':{'master-intent','master-mux'},'film':{'timeline','final-decoded','sequence','shot','continuity','audiovisual-review','playback'},
 'semantic-review-job-set':{'semantic-jobs','semantic-review-queue-ack','dispatch'},'coverage':{'coverage-file'},'chapter-coverage':{'chapter-coverage-replay'},
}
from studio import native_character_contract as NC
GATE_FLOOR.update(NC.GATES)
from studio import optical_profile as OPT
GATE_FLOOR.update({k:set(v) for k,v in OPT.GATES.items()})
OWNER_FLOOR=NC.OWNERS|OPT.OWNERS|{'provider-spending-envelope','provider-request-input','supplied-background-source-owner','supplied-background-observed-owner','supplied-projection-model-owner','supplied-projection-target-owner','grounded-turn-force-owner','ordinary-prop-master-owner','historical-env-prior-owner','historical-env-current-owner','prop-render-owner','aperture-kinematic-owner','adaptive-metric-owner','environment-art-owner','ordinary-auxiliary-authority','preview-technical-owner','source-rights','playback','render','bloodshot-art','master-mux','preview-render','art-dispatch','bloodshot-execute'}
REVIEWER_FLOOR=NC.REVIEWERS|OPT.REVIEWERS|{'provider-quote-input','provider-attestation-input','provider-preflight-input','provider-readiness-input','provider-start-input','provider-terminal-input','provider-billing-input','supplied-background-source-review','supplied-projection-model-review','supplied-projection-target-review','grounded-turn-force-reviewer','ordinary-prop-audiovisual-review','typed-scene-editorial-review','historical-env-prior-reviewer','historical-env-current-reviewer','ordinary-prop-whole-visual-review','prop-isolation-review','aperture-kinematic-reviewer','adaptive-metric-source-review','semantic-review-queue-ack','ordinary-auxiliary-design-review','ordinary-auxiliary-art-review','native-render-capability-review','native-amodal-packet-review','preview-observer-capability-review','preview-backend-isolation','preview-scene-review','narration-witness','source-listening',*(k + '-review' for k in ('provider-auth-attestation', 'provider-billing-attestation', 'provider-quota-attestation', 'studio-readiness')),'executor-isolation','executor-started','executor-delivery-content','executor-terminal','provider-charge-source','provider-art-charge','executor-settlement','bloodshot-isolation','cel-sequence-review','cel-observer-capability-review'}
def finishing_gate_versions():
    """Use actual shipped implementations, not old hardcoded rule strings.
    Static scope still cannot confer machine/reviewer/owner approval."""
    from render import worker as RW,raster_provenance as RPV,proof_on_record as RPO,bloodshot_layers as BL,isolated_backend as IB,candidate_coordinator as CC
    from film import mux_coordinator as MC,visual_video as VV,ordinary_prop_master as PM,ordinary_prop_playback as PB
    from render import observed_render as OBR
    import final_on_record as FIN
    import bodies,rendered,timeline
    from render import backend_qualification as BQ,raster_source_evidence as NRS
    from motion import grounded_turn_force_authority as TF,seat_cycle_force_work as SF,seat_cycle_record as SR,elevated_step_record as ER,elevated_step_force_work as EF
    return {ER.KIND:{'elevated-step':ER.RULES,'source-authority':'not-built'},EF.KIND:{EF.GATE:EF.RULES},SR.KIND:{'seat-cycle':SR.RULES,'source-authority':'not-built'},SF.KIND:{SF.GATE:SF.RULES},TF.WORK:{TF.WG:TF.WORK_RULES},TF.REVIEW:{TF.QG:TF.REVIEW_RULES,TF.RG:TF.RR,TF.OG:TF.OR},TF.KIND:{TF.SG:TF.RULES},TF.DIAG_WORK:{TF.DG:TF.DIAG_RULES},**{k:{g:PB.RULES,**({PB.HUMAN:PB.HUMAN_RULE} if k==PB.JOB else {})} for k,g in PB.GATES.items()},PM.INTENT:{PM.INTENT_GATE:PM.RULES,PM.OWNER:PM.OWNER_RULE},PM.MASTER:{PM.MASTER_GATE:PM.RULES},PM.DECODED:{PM.DECODE_GATE:PM.RULES},'bloodshot-runtime-observation':{'runtime-qualification':BQ.RULES},'bloodshot-executable':{'source-record':IB.RULES},
        'bloodshot-backend':{'backend':IB.RULES,IB.REVIEW:IB.REVIEW_RULE,IB.OWNER:IB.OWNER_RULE},
        'bloodshot-raster':{'bloodshot-raster':BL.RASTER_RULES,'raster-source-evidence':NRS.RULES},
        'bloodshotlayers':{'bloodshot-pixels':BL.RULES,'raster-provenance':RPV.RULES,'bloodshot-art':'owner-art-1'},
        'bloodshot-render-candidate':{'bloodshot-render-worker':RW.RULES,'render-proof':RPO.RULES,'render-raster-provenance':RPV.RULES,'isolated-execution':CC.RULES},
        'video':{'delivered':timeline.RULES+'+'+VV.RULES},'rendered':{'rendered':rendered.RULES+'+'+bodies.RULES+'+'+OBR.RULES},'final-mux-intent':{'master-intent':MC.MW.RULES,'master-mux':'owner-master-1'},'film':{'final-decoded':FIN.RULES}}

def scope_data(raw,pin,project_raw,project):
    need(isinstance(raw,bytes) and hash_ok(pin) and sha(raw)==pin,'independently pinned production scope required')
    s=strict(raw);required=set('format project project_sha256 source_mode source_sha256 audio_mode cast rates bindings auxiliary'.split())
    need(type(s) is dict and required<=set(s)<=required|{'sound_mode','character_mode','render_mode','environment_mode','local_plans'},'wrong production scope fields')
    need(s.get('render_mode','bloodshot') in OPT.MODES and s.get('render_mode','bloodshot')==project.get('render_mode','bloodshot'),'independent render profile differs from exact project')
    need(s.get('character_mode','supplied') in ('supplied','native-generated','native-reuse'),'unknown character mode')
    need(environment_profile(s.get('character_mode','supplied'),s.get('render_mode','bloodshot'),s.get('environment_mode'))==environment_profile(s.get('character_mode','supplied'),s.get('render_mode','bloodshot'),project.get('environment_mode')),'independent environment profile differs from exact project')
    need(s.get('sound_mode','procedural') in ('procedural','local-sfx'),'unknown sound mode')
    need(s['format']==FORMAT and s['project']==project['name'] and s['project_sha256']==sha(project_raw) and hash_ok(s['source_sha256']),'scope not bound to exact project/source')
    need(s['rates']==rates_of(project),'independent scope rate differs from project rates')
    need(isinstance(s['bindings'],dict) and isinstance(s['auxiliary'],list),'role bindings and auxiliary roster required')
    need(len(set(s['auxiliary']))==len(s['auxiliary']) and all(ident(i) for i in s['auxiliary']),'bad auxiliary stage roster')
    if 'local_plans' in s:
        from studio import typed_plan_bindings as TP
        TP.validate_shape(s,project)
    return s

def source_outputs(st,home,policy,root):
    # Same runner/preflight ID convention, no source registration or read.
    out=[]
    if 'files' not in st:
        for o in st['makes']:out.append(dict(id=o['id'],kind=o['kind'],path=o['path'],fps=o.get('fps'),**({'draws':o['draws']} if 'draws' in o else {})))
        return out
    k=st.get('kind','code')
    for f in st['files']:
        p=(root/f).resolve()
        if k in policy.get('given',[]):i=f'{k}:{p.stem}';kind=k
        else:
            i='src:'+os.path.relpath(p,root if p==root or root in p.parents else home)
            kind=k if k in ('panel','data','report') else 'code' if p.suffix=='.py' else 'data'
        out.append(dict(id=i,kind=kind,path=str(p),fps=None,source=True,hash=(st.get('assets',{}).get(f) or {}).get('sha256')))
    return out

class OutputPaths:
    """Exact casefolded path-prefix uniqueness in O(path depth).
    Empty tuple preserves the old conservative conflict semantics."""
    def __init__(self):self.tree={}
    def add(self,parts):
        node=self.tree
        for part in parts:
            need(None not in node,'conflicting output path')
            node=node.setdefault(part,{})
        need(not node,'conflicting output path')
        node[None]=True

def project_structure(p,policy,root,home):
    need(isinstance(p,dict) and ident(p.get('name')) and isinstance(p.get('stages'),list) and p['stages'],'invalid declared project')
    from studio import legacy_fence
    legacy=legacy_fence.issues(p,root);need(not legacy,'; '.join(legacy))
    by={};out={};ids=set();paths=OutputPaths();edges={}
    for st in p['stages']:
        i=st.get('id');need(ident(i) and i not in by and ident(st.get('department')),'duplicate/invalid stage or department')
        need(('run'in st)!=('files'in st),'stage is neither exactly command nor source')
        d=st.get('needs',[]);need(isinstance(d,list) and len(d)==len(set(d)) and all(j in by for j in d),'stage dependency unknown, forward or cyclic')
        if 'files'in st:need(isinstance(st['files'],list) and st['files'] and not d and 'inputs' not in st and 'guard_inputs' not in st,'source stage cannot silently declare executable dependency or selection')
        else:
            need(isinstance(st['run'],list) and len(st['run'])>=2 and st['run'][0]=='{py}' and all(isinstance(a,str) for a in st['run']),'worker command not validated Python runner command')
            need(isinstance(st.get('makes'),list) and st['makes'],'missing executable outputs')
        v=source_outputs(st,home,policy,root)
        for o in v:
            need(isinstance(o['id'],str) and o['id'] and o['id'] not in ids,'duplicate output artifact id '+str(o['id']));ids.add(o['id'])
            if 'run'in st:
                q=Path(o['path']);need(not q.is_absolute() and '..' not in q.parts and all(not x.startswith('.') for x in q.parts),'unsafe project output path')
                paths.add(tuple(x.casefold() for x in q.parts))
        by[i]=st;out[i]=v;edges[i]=set(d)
    # Reuse the *actual* current closed runner selection validator, including
    # exact complement guard_inputs for a whole omitted dependency. A guard
    # cannot satisfy a selected source role, but remains in M0 ancestry.
    from studio import run as RUN
    roster={i:[o['id'] for o in v] for i,v in out.items()}
    selected={};guards={}
    for i,st in by.items():
        available={o['id']:(d,o) for d in st.get('needs',[]) for o in out[d]}
        try:chosen=RUN.selected_inputs(st,roster)
        except ValueError as e:raise ContractError('wrong exact selected/guard inputs for '+i+': '+str(e)) from e
        # Actual coordinator moves every selected implementation code record
        # into guards after declared selection; preserve that effective role.
        try:mode=RUN.coordinator_mode(st)
        except ValueError:mode=None # explicit mode fault reported below
        if mode in RUN.CODE_GUARD_MODES:chosen=[x for x in chosen if available[x][1]['kind']!='code']
        selected[i]={x:available[x] for x in chosen}
        guards[i]={x:v for x,v in available.items() if x not in selected[i]}
    from plan import story_scene_graph as TSG
    try:
        TSG.validate(p,home,root,outputs=out,selected=selected,guards=guards)
        from studio import typed_actor_inputs as AI
        AI.validate_project(p)
    except (ValueError,TypeError,KeyError,AttributeError) as e:raise ContractError('typed scene graph: '+str(e)) from e
    return by,out,edges,closure(by,edges),selected,guards

SEAT_DIAGNOSTIC_ROLES=('seat-diagnostic-stage','seat-diagnostic-motion','seat-cycle-proof','seat-cycle-force-work-order')
def seat_diagnostic_shape(role,st,selected):
    """Exact closed DG legacy declaration match, no actual execution.
    The report sibling is distinctly typed and cannot fill a source role."""
    try:
        if role not in SEAT_DIAGNOSTIC_ROLES:return False
        from studio import department_graph as DG
        from motion import seat_cycle_force_work as SF
        kind={'seat-diagnostic-stage':'stage','seat-diagnostic-motion':'motion'}.get(role,role)
        makes=st['makes'];main=[o for o in makes if o['kind']==kind];need(len(main)==1,'exact seat role primary output');i=main[0]['id'];params={'output_id':i};cmd=st['run']
        rows=[o for _,o in selected.values()];kinds=Counter(o['kind'] for o in rows if o['kind']!='code')
        one=lambda k:next(o['id'] for o in rows if o['kind']==k)
        if role in ('seat-diagnostic-stage','seat-diagnostic-motion'):
            wanted=Counter({'plan-2':1,'metric-layout':1})
            if role=='seat-diagnostic-motion':wanted+=Counter({'stage':1,'skeleton':1,'data':1})
            need(kinds==wanted,'exact diagnostic stage/motion source roles')
            expected=['{py}','motion/worker.py','--inputs','{inputs}','--mode',kind,'--plan',one('plan-2'),'--layout',one('metric-layout'),'--output','{stage}/'+i,'--diagnostic']
            if role=='seat-diagnostic-motion':
                need(len(cmd)==len(expected)+6 and cmd[-2]=='--skeleton' and '=' in cmd[-1],'exact explicit skeleton clause')
                key,rig=cmd[-1].split('=',1);need(rig==one('skeleton'),'wrong selected rig');params['rig_bindings']={key:rig}
                expected+=['--stage',one('stage'),'--model',one('data'),'--skeleton',key+'='+rig]
        elif role=='seat-cycle-proof':
            need(kinds==Counter({'plan-2':1,'metric-layout':1,'stage':1,'motion':1,'data':1,'skeleton':1}),'exact selected seat proof roles')
            expected=['{py}','motion/seat_cycle_record.py','--inputs','{inputs}','--output','{stage}/'+i,'--diagnostic']
        else:
            need(kinds==Counter({'plan-2':1,'metric-layout':1,'stage':1,'motion':1,'data':1,'skeleton':1,'seat-cycle-proof':1}),'exact selected seat work roles')
            expected=['{py}',SF.WORKER,SF.KIND]
        worker,dept,out=DG.declaration(role,st['id'],params)
        return st.get('diagnostic') is True and st.get('department')==dept and makes==out and cmd==expected
    except (ValueError,TypeError,KeyError,IndexError,StopIteration,AttributeError):return False

def expected_coordinator(role,sound_mode='procedural',audio_mode='wordless',character_mode='supplied',source_mode='typed-text',render_mode='bloodshot',environment_mode=None):
    from studio import provider_tool_validation as V
    if role in ('typed-scene-asset-source-authority','typed-scene-design-work-orders',
                'typed-scene-original-design-intent'):return role
    if role=='scene-design-art-jobs':return 'design-art-jobs'
    if role.startswith('scene-design-'):
        from studio import typed_cast_projection as shared
        if role in shared.MODES:return shared.MODES[role]
    if role in V.ROLES:return V.MODE
    from studio import provider_attestation as PA
    if role in PA.ROLE_KEYS:return PA.MODE
    from studio import provider_preflight_stage as PF
    if PF.applies(role):return PF.MODE
    from studio import provider_readiness_stage as RD
    if RD.matches(role):return RD.MODE
    from finish import art_execution as AE
    if AE.lane(role):return AE.MODE
    from studio import provider_settlement_stage as PBS
    if PBS.matches(role):return PBS.MODE
    from studio import provider_terminal_stage as PT
    if PT.matches(role):return PT.MODE
    from studio import art_executor_runtime as RT
    if RT.lane(role):return RT.MODE
    from studio import provider_position as PP
    if PP.role(role):return PP.MODE
    if role in ('art-provider-request','environment-provider-request','scene-design-provider-request') or role.startswith(('design-provider-request@','component-provider-request@')):
        from studio import provider_request_stage as PRQ
        PRQ.profile(role)
        return PRQ.MODE
    if environment_mode=='supplied-source':
        from studio import native_environment_contract as NEC
        from world import supplied_background_frame_proof as SBFP
        if role==SBFP.KIND:return SBFP.KIND
        c=NEC.supplied_coordinator(role)
        if c is not None:return c
    if role=='renderer-backend':return 'bloodshot-backend'
    if role=='render-request':return 'approved-render-request'
    if role=='source-reaction-scope':return role
    if role.startswith('ordinary-prop-visual-video@'):return 'ordinary-prop-visual-video'
    from film import ordinary_prop_master as PM,ordinary_prop_playback as PB
    if role.split('@',1)[0] in (*PM.MODES,*PB.MODES):return role.split('@',1)[0]
    if role in ('ordinary-prop-actor-frame-semantics','ordinary-prop-actor-sequence-semantics'):return role
    if role in ('historical-environment-source-proof','historical-environment-candidate','historical-environment-readoption','ordinary-prop-visual-story-jobs','ordinary-prop-visual-story-review','world-geometry-role-candidate','ordinary-prop-scene-visible-mask','ordinary-prop-scene-amodal-job','ordinary-prop-scene-amodal-mask','ordinary-prop-scene-empty-plate','finite-world-occlusion-candidate','ordinary-prop-scene-frame-acquisition','ordinary-prop-scene-frame-proof','ordinary-prop-rendered','source-performance-requirements','source-performance-treatment','native-obligation-intent','native-prop-contact-force-proof','ordinary-prop-amodal-job','ordinary-prop-amodal-acquisition','ordinary-prop-amodal-proof','ordinary-prop-amodal-complete','ordinary-prop-scene','ordinary-prop-backend','ordinary-prop-render-candidate','ordinary-prop-render-readback','ordinary-prop-raster','ordinary-prop-ledger','prop-render-work','prop-layer-scope','prop-raster-request-set'):return role
    if character_mode!='supplied' and role in ('stage','motion','camera'):return 'approved-native-'+role
    if character_mode!='supplied' and role in ('world-source-evidence','world-directive-evidence','wind-transition-evidence'):return 'world-source-evidence-adopt'
    if character_mode!='supplied' and role=='world-directives':return 'approved-world-directives'
    if character_mode!='supplied' and role in ('wind-source','wind-contract','wind-pin','wind-field'):return 'approved-'+role
    if character_mode!='supplied' and role in ('air-model-calibration-request','air-model-calibration'):return role
    if character_mode!='supplied' and role in ('actor-plan','air-roster','air-spec','world-compile'):return 'approved-actor-state-plan' if role=='actor-plan' else 'approved-'+role
    if character_mode!='supplied' and role in ('grounded-jump-force-diagnosis','grounded-jump-force-work-order','grounded-jump-force-calibration-review','grounded-jump-force-model-proof'):return role
    if character_mode!='supplied' and role in ('grounded-jump-calibration-review','grounded-jump-source-authority'):return role
    if role=='adaptive-geometry-claims':return 'adaptive-geometry-claims-generated'
    if role in ('metric-source-work-order','metric-source-candidate'):return role
    if character_mode!='supplied' and role in ('adaptive-geometry-review','approved-adaptive-constraints','layout'):return 'approved-adaptive-layout' if role=='layout' else role
    if role in ('source-continuity-requirements','approved-source-continuity','approved-continuity-authoring','approved-continuity-compile','source-continuity','continuity-authoring','continuity-compile','native-continuity-proof'):return role
    if role=='approved-native-state-join':return role
    if role in ('aperture-joint-bridge-candidate','aperture-ready-arm-candidate','aperture-stance-candidate','coupled-aperture-candidate','aperture-kinematic-review','aperture-source-authority','native-aperture-state','aperture-motion-candidate'):return role
    if role in ('aperture-work','precipitation-retention-model','qualified-precipitation-work','precipitation-model-request','precipitation-model-qualification'):return role
    if role in ('precipitation-authoring','precipitation-spec','precipitation-tracks','precipitation-exposure'):return role
    if (render_mode=='optical' or role in OPT.SHARED_METRIC_ROLES) and OPT.coordinator(role,native=character_mode!='supplied'):return OPT.coordinator(role,native=character_mode!='supplied')
    if character_mode!='supplied':
        from studio import native_environment_contract as NEC
        if role in NEC.MODES:return NEC.MODES[role]
        if role=='native-environment-surface-package':return role
        if role in ('background-requests','background-observation'):return 'native-'+role
    if role in ('grounded-turn-force-work-order','grounded-turn-force-source-review','grounded-turn-force-authority','grounded-turn-force-diagnostic-work-order'):return role
    if role in ('seat-cycle-force-work-order','elevated-step-force-work-order'):return role
    if role=='renderer-profile-recommendation':return role
    if role in ('department-work-roster','typed-scene-department-roster'):return 'department-work-roster'
    if role in ('typed-story-scene-assembly','typed-story-scene-jobs','typed-story-scene-join','finite-fracture-candidate'):return role
    if role=='source-normalized':return 'normalize-source'
    if role=='reader-work-orders':return 'reader-work-orders'
    if role=='prior-chapter-source-context':return 'chapter-current-source-replay'
    if role in ('reader-commitment-set','reader-reveal-set','reader-reveal-register','reader-reveal-comparison'):return role
    if role=='approved-chapter-coverage':return role
    if role=='chapter-source-integrity':return role
    if role=='prior-series-research':return 'series-research'
    if role=='series-research-continuity':return role
    if role=='reading-comparison':return 'normalize-reading'
    if role=='original-plan' or role=='plan' and audio_mode=='wordless':return 'compile-plan'
    if role=='series-research' or character_mode!='supplied' and role=='chapter-coverage':return role
    if character_mode!='supplied' and role=='guides':return 'native-guide-numerical-record'
    if character_mode!='supplied':
        for mode in ('preview-technical-plan','preview-alignment','preview-acceptance','preview-render-execution','preview-rgba','preview-labels','preview-depth','preview-joints','preview-visual-job','preview-visual-observation','preview-visual-judgement'):
            if role.startswith(mode+'@'):return {'preview-labels':'native-preview-label-map','preview-depth':'native-preview-depth-map','preview-joints':'native-preview-joint-readback'}.get(mode,'native-'+mode)
    if character_mode=='native-reuse':
        name=role.split('@',1)[0]
        if name=='character-source-context' and source_mode=='chapter-package':return None
        if name in NC.REUSE_MODES:return NC.REUSE_MODES[name]
    if character_mode=='native-generated':
        name=role.split('@',1)[0]
        if name=='character-source-context' and source_mode=='chapter-package':return None
        if name in NC.MODES:return NC.MODES[name]
    if role=='native-visible-acquisition':return 'native-render-visible-acquisition'
    if role in ('face-hand-frame-proof','face-hand-coverage'):return role
    if role in ('mouth-frame-proof','mouth-coverage'):return 'speech-'+role
    if role=='mouth-source-requirements':return role
    if role=='mouth-calibration':return 'mouth-component-calibration'
    if role=='native-frame-observation':return 'native-render-frame-observation'
    if role.startswith('visual-video@'):return 'visual-video'
    if role.startswith('semantic-review-jobs@'):return 'semantic-review-job-set'
    if role=='observed-render':return 'observed-render'
    if role=='narration':return 'narration-set'
    if role=='reviewed-narration-timing':return role
    if role=='plan' and audio_mode=='spoken':return 'reviewed-narration-plan'
    if role in ('sound-delivery-credit-work','local-sfx-duck-intent'):return role
    if role=='sound-procurement':return 'sound-procurement'
    if role=='reviewed-sfx-binding':return 'reviewed-sfx-binding'
    if role=='local-sfx-mix-plan':return 'local-sfx-plan'
    if role=='sound-worker':return 'local-stems' if sound_mode=='local-sfx' else 'sound-stems'
    if role=='sound-master':return 'local-master' if sound_mode=='local-sfx' else 'sound-master'
    if role=='cel-jobs':return 'jobs'
    if role in ('native-observed-mask','native-amodal-job','native-amodal-mask','native-observed-empty-plate'):return {'native-observed-mask':'native-render-visible-mask','native-amodal-job':'native-render-amodal-job','native-amodal-mask':'native-render-amodal-mask','native-observed-empty-plate':'native-render-empty-plate'}[role]
    if role=='cel-returns':return 'returns'
    if role=='cel-observed':return 'native-cel-picture-observation'
    if role=='cel-sequence':return 'native-cel-sequence-observation'
    if role in ('cel-raw','cel-delivery','cel-painted','cel-transparent'):return 'production-'+role
    if role in ('ordinary-auxiliary-recipe','ordinary-auxiliary-paint'):return role
    if role in ('actor-raster','background-raster','transparent-raster','effect-raster'):return 'raster'
    if role=='layer-ledger':return 'ledger'
    if role=='render-candidate':return 'candidate'
    if role.startswith('mux-intent@'):return 'intent'
    if role.startswith('film@'):return 'master'
    return None

ORDINARY_PROP_CHAIN=('ordinary-prop-raster','ordinary-prop-ledger','ordinary-prop-scene','ordinary-prop-backend','ordinary-prop-render-candidate','ordinary-prop-render-readback','ordinary-prop-amodal-capability','ordinary-prop-amodal-job','ordinary-prop-amodal-acquisition','ordinary-prop-amodal-proof','ordinary-prop-amodal-complete','native-prop-contact-force-proof','ordinary-prop-scene-frame-acquisition','ordinary-prop-scene-frame-proof','ordinary-prop-rendered','ordinary-prop-actor-frame-semantics','ordinary-prop-actor-sequence-semantics','ordinary-prop-visual-story-jobs','ordinary-prop-visual-story-review','ordinary-prop-scene-visible-mask','ordinary-prop-scene-amodal-job','ordinary-prop-scene-amodal-mask','ordinary-prop-scene-empty-plate',*(f'ordinary-prop-visual-video@{f}' for f in RATES))
def ordinary_prop_chain_missing(bound,profile=None):
    """A prop-aware production branch is optional only as a whole. Once
    selected it cannot erase its dependent independent evidence by omitting
    an optional role. The legacy ordinary base ledger separately refuses
    actual prop art, and no media is admitted by this structure check."""
    present={k for k in ORDINARY_PROP_CHAIN if bound.get(k)}
    return [] if not present and profile!='ordinary-prop' else [k for k in ORDINARY_PROP_CHAIN if k not in present and k != 'ordinary-prop-scene-amodal-job']

def native_metric_request_links(by,selected,bound):
    """Exact scoped source frontier; independent runtime request replay still required."""
    faults=[]
    ids=lambda role:set(bound.get(role,[]))
    def issue(code,role,detail,stage):faults.append(dict(code=code,role=role,detail=detail,stage=stage))
    for upstream,downstream,mode in (
        ('optical-environment-measurement-intent','optical-environment-measurement',OPT.EV.OBS_KIND),
        ('optical-actor-coverage-intent','optical-actor-coverage',OPT.N.COVER),
        ('optical-actor-depth-intent','optical-actor-depth',OPT.N.DEPTH)):
        for i in ids(upstream):
            own=by[i].get('makes',[{}])[0];aid=own.get('id')
            hits=[j for j in ids(downstream) if aid in selected[j]]
            if len(hits)!=1:
                issue('NATIVE_METRIC_REQUEST_CONSUMER',upstream,'each derived request must have exactly one selected observation consumer',i);continue
            j=hits[0];target=by[j].get('makes',[{}])[0]
            if target.get('kind')!=mode or any(own.get(k)!=target.get(k) for k in ('fps','shot','frames','logical')) or list(selected[j])!=[*selected[i],aid]:
                issue('NATIVE_METRIC_REQUEST_SCOPE',downstream,'exact same native request clock/logical and ordered selected sources before importer',j)
        for j in ids(downstream):
            refs=[(dep,x) for dep,x in selected[j].values() if x['kind']==OPT.MR.KIND]
            if len(refs)!=1 or refs[0][0] not in ids(upstream):
                issue('NATIVE_METRIC_REQUEST_CONSUMER',downstream,'exact corresponding canonical native metric request selected, not legacy or guard-only',j)
    return faults

def native_frame_attestation_links(by,selected,bound):
    """Exact selected current eight-parent request and unique aggregate slot."""
    faults=[];up=set(bound.get('optical-frame-attestation',[]));down=set(bound.get('optical-source-proof',[]))
    def issue(role,stage,why):faults.append(dict(code='NATIVE_FRAME_ATTESTATION_SCOPE',role=role,stage=stage,detail=why))
    if not up and not down:return faults
    for j in down:
        chosen=list(selected[j]);kinds=[x['kind'] for _,x in selected[j].values()]
        try:n=OPT.OP.source_roles(kinds)
        except (ValueError,KeyError,TypeError):issue('optical-source-proof',j,'exact ordered native optical source proof roles');continue
        if kinds[-1]!=OPT.FR.KIND:
            issue('optical-source-proof',j,'native source proof requires derived current frame attestation requests');continue
        for slot,aid in enumerate(chosen[5+3*n:]):
            i,rawdecl=selected[j][aid]
            ordered=chosen[:5]+[chosen[5+slot],chosen[5+n+slot],chosen[5+2*n+slot]]
            own=by.get(i,{}).get('makes',[{}])[0]
            rawdep,raw=selected[j][chosen[5+2*n+slot]];rawd=next((x for x in by.get(rawdep,{}).get('makes',[]) if x['id']==raw['id']),{})
            if i not in up or own.get('id')!=aid or own.get('kind')!=OPT.FR.KIND or list(selected[i])!=ordered or any(own.get(k)!=rawd.get(k) for k in ('fps','shot','frames')):
                issue('optical-frame-attestation',i,'exact current native source frame request/aggregate slot and selected source identities')
    for i in up:
        own=by[i].get('makes',[{}])[0];aid=own.get('id')
        if sum(aid in selected[j] for j in down)!=1:
            issue('optical-frame-attestation',i,'each current native frame request must be selected by exactly one aggregate')
    return faults

def native_camera_request_links(by,selected,bound):
    """Optional source-acquisition branch, exact once present, never raw alias."""
    faults=[];up=set(bound.get('optical-camera-intent',[]));down=set(bound.get('optical-calibrated-view-job',[]))
    packs={j for k,v in bound.items() if k.startswith(('asset-pack@','multiview-link@')) for j in v}
    def issue(role,stage,why):faults.append(dict(code='NATIVE_CAMERA_REQUEST_SCOPE',role=role,stage=stage,detail=why))
    for i in up:
        own=by[i].get('makes',[{}])[0];aid=own.get('id')
        hits=[j for j in down if aid in selected[j]]
        if len(hits)!=1:issue('optical-camera-intent',i,'each current derived camera request must have exactly one selected view job');continue
        j=hits[0];target=by[j].get('makes',[{}])[0]
        srcpack=[dep for dep,x in selected[i].values() if x['kind'] in ('asset-pack','approved-multiview-asset-pack')]
        if len(srcpack)!=1 or srcpack[0] not in packs:issue('optical-camera-intent',i,'exact selected canonical actor pack role, never all cast or a foreign alias')
        if target.get('kind')!=OPT.CA.JOB or own.get('kind')!=OPT.CR.KIND or any(own.get(k)!=target.get(k) for k in ('fps','shot','frames','logical','view')) or list(selected[j])!=[*selected[i],aid]:
            issue('optical-calibrated-view-job',j,'exact current native camera request pose/frame/view and ordered selected source IDs')
    for j in down:
        refs=[(dep,x) for dep,x in selected[j].values() if x['kind']==OPT.CR.KIND]
        if len(refs)!=1 or refs[0][0] not in up:
            issue('optical-calibrated-view-job',j,'exact current corresponding native camera request selected, not legacy or guard-only')
    return faults

def native_view_request_links(by,selected,bound):
    """Exact current independently supplied delivery and derived job scopes."""
    faults=[];up=set(bound.get('optical-calibrated-view-intent',[]));down=set(bound.get('optical-calibrated-pose-view',[]))
    jobs=set(bound.get('optical-calibrated-view-job',[]));deliveries=set(bound.get('optical-calibrated-view-delivery',[]))
    def issue(role,stage,why):faults.append(dict(code='NATIVE_VIEW_REQUEST_SCOPE',role=role,stage=stage,detail=why))
    for i in up:
        own=by[i].get('makes',[{}])[0];aid=own.get('id');hits=[j for j in down if aid in selected[j]]
        if len(hits)!=1:issue('optical-calibrated-view-intent',i,'each current derived view request must have exact one selected view consumer');continue
        j=hits[0];target=by[j].get('makes',[{}])[0]
        camera=[(dep,x) for dep,x in selected[i].values() if x['kind']==OPT.CA.JOB];delivery=[dep for dep,x in selected[i].values() if x['kind']==OPT.CA.DELIVERY]
        if len(camera)!=1 or camera[0][0] not in jobs or len(delivery)!=1 or delivery[0] not in deliveries or 'files' not in by[delivery[0]] or selected[delivery[0]]:
            issue('optical-calibrated-view-intent',i,'exact canonical view job and separately supplied original delivery root, not derived media')
        else:
            jo=next((o for o in by[camera[0][0]].get('makes',[]) if o['id']==camera[0][1]['id']),{})
            if any(own.get(k)!=jo.get(k) for k in ('fps','shot','frames','logical','view')):issue('optical-calibrated-view-intent',i,'exact current camera pose/tick/view')
        if target.get('kind')!=OPT.CA.VIEW or own.get('kind')!=OPT.VR.KIND or any(own.get(k)!=target.get(k) for k in ('fps','shot','frames','logical','view')) or list(selected[j])!=[*selected[i],aid]:
            issue('optical-calibrated-pose-view',j,'exact current derived view request pose/frame/view and ordered selected job/delivery')
    for j in down:
        refs=[(dep,x) for dep,x in selected[j].values() if x['kind']==OPT.VR.KIND]
        if len(refs)!=1 or refs[0][0] not in up:
            issue('optical-calibrated-pose-view',j,'exact current corresponding native view request selected, not legacy or guard-only')
    return faults

def native_reference_request_links(by,selected,bound):
    """Exact current calibrated view roster and same typed reference scope."""
    faults=[];up=set(bound.get('optical-calibrated-reference-intent',[]));down=set(bound.get('optical-actor-reference',[]));viewstages=set(bound.get('optical-calibrated-pose-view',[]))
    def issue(role,stage,why):faults.append(dict(code='NATIVE_REFERENCE_REQUEST_SCOPE',role=role,stage=stage,detail=why))
    for i in up:
        own=by[i].get('makes',[{}])[0];aid=own.get('id');hits=[j for j in down if aid in selected[j]]
        if len(hits)!=1:issue('optical-calibrated-reference-intent',i,'each current derived reference request must have exactly one selected reference consumer');continue
        j=hits[0];target=by[j].get('makes',[{}])[0]
        views=[(dep,x) for dep,x in selected[i].values() if x['kind']==OPT.CA.VIEW]
        rows=[next((o for o in by[dep].get('makes',[]) if o['id']==x['id']),{}) for dep,x in views]
        if not 2<=len(rows)<=16 or len({r.get('view') for r in rows})!=len(rows) or any(dep not in viewstages for dep,_ in views) or any(any(r.get(k)!=own.get(k) for k in ('fps','shot','frames','logical')) for r in rows):
            issue('optical-calibrated-reference-intent',i,'exact 2–16 canonical distinct calibrated views of one pose/frame/logical part')
        if own.get('kind')!=OPT.RR.KIND or target.get('kind')!=OPT.CA.REF or any(own.get(k)!=target.get(k) for k in ('fps','shot','frames','logical')) or list(selected[j])!=[*selected[i],aid]:
            issue('optical-actor-reference',j,'exact current derived reference request pose/frame and ordered selected base/view identities')
    for j in down:
        refs=[(dep,x) for dep,x in selected[j].values() if x['kind']==OPT.RR.KIND]
        if len(refs)!=1 or refs[0][0] not in up:
            issue('optical-actor-reference',j,'exact corresponding selected derived native reference request, not legacy or guard-only')
    return faults

def _pose_audit(s,req,by,bound,mapped,local_ids,actors,packets):
    """Partition replayed pose workers only in the current audit, never the project."""
    extra=packets['declarations']
    references=actors['roles'].keys()|packets['roles'].keys()
    shared=actors['shared_producers'].keys()|packets['shared_producers'].keys()
    need(extra and not extra.keys() & (references|bound.keys()|s['bindings'].keys())
         and not packets['roles'].keys() & (actors['roles'].keys()|bound.keys())
         and not packets['shared_producers'].keys() & actors['shared_producers'].keys(),
         'reused pose or design evidence')
    owners={}
    aux=Counter(s['auxiliary'])
    for k,ids in extra.items():
        rule=req[k]
        need(rule.id==k and rule.mode=='production' and not rule.optional and
             isinstance(ids,list) and ids and (rule.many or len(ids)==1),'invalid pose role')
        for i in ids:
            need(i in by and aux[i]==1 and i not in owners and i not in mapped
                 and i not in local_ids and i not in shared,'missing or reused pose worker')
            owners[i]=k
    view=dict(s,bindings={**s['bindings'],**extra},auxiliary=[i for i in s['auxiliary'] if i not in owners])
    report=dict(actors,roles={**actors['roles'],**packets['roles']},
                shared_producers={**actors['shared_producers'],**packets['shared_producers']},
                pose_evidence=packets['evidence'])
    return view,{**bound,**extra},{**mapped,**owners},report


def _missing_inputs(role,rule,req,scope,character_mode,edges,ids):
    """Check direct edges after resolving any verified shared cast references."""
    missing={i for name in rule.direct+rule.guard_direct for i in ids(name)}-edges
    # A scene job and pack have the correct kinds but do not, by
    # themselves, prove the individual plan's acquisition. A required
    # predecessor with no binding cannot disappear from this check.
    if ('local_plans' in scope and character_mode=='native-generated'
            and role.partition('@')[0] in ('design-observation','design-recipe')):
        missing.update(k for k in rule.direct if not req[k].optional and not ids(k))
    # Projected drawing requests remain proposals. Incidental local
    # edges cannot stand in for missing roles or reviewed previews.
    if ('local_plans' in scope and character_mode=='native-generated'
            and role in ('cel-jobs','art-provider-request')):
        missing.update(k for k in rule.direct+rule.guard_direct if not req[k].optional and not ids(k))
    return missing


def examine(project_raw,scope_raw,scope_sha,*,policy,routes,root=ROOT,home=None,current_manifest=None,current_stages=None):
    """Pure static assertion. Actual project loader should also validate path
    rules/command lineage before running. Returns candidate preflight contract
    only for complete canonical stage mapping, with all known holds separate."""
    root=Path(root).resolve();home=Path(home or root).resolve();p=strict(project_raw);s=scope_data(scope_raw,scope_sha,project_raw,p)
    sound_mode=s.get('sound_mode','procedural');character_mode=s.get('character_mode','supplied');render_mode=s.get('render_mode','bloodshot');environment_mode=environment_profile(character_mode,render_mode,s.get('environment_mode'));supplied_env=environment_mode=='supplied-source';req=requirements(s['source_mode'],s['audio_mode'],s['cast'],s['rates'],sound_mode,character_mode,render_mode,environment_mode)
    pcm_kind='local-sfx-stem-pcm' if sound_mode=='local-sfx' else 'sound-worker-pcm';report_kind='local-sfx-stem-report' if sound_mode=='local-sfx' else 'sound-worker-report'
    by,outs,edges,anc,selected,guards=project_structure(p,policy,root,home)
    from studio import typed_audio_intent as TAI
    TAI.verify_scope(p,s,home,by,outs)
    from studio import typed_scene_discovery as TSD
    TSD.verify_model(p,s,home,by,outs,req)
    local_ids=set()
    if 'local_plans' in s:
        from studio import typed_plan_bindings as TP
        local_ids=TP.verify_scope(p,s,home,(by,outs,edges,anc,selected,guards),manifest=current_manifest)
        from studio import typed_actor_projection as TIP
        graph=(by,outs,edges,anc,selected,guards)
        req,s=TIP.project(p,s,home,graph,req)
        from studio import typed_catalog_projection as catalog
        extra=catalog.project(p,s,home,graph,req)
        if extra:
            declared={i for stages in extra.values() for i in stages}
            s=dict(s,bindings={**s['bindings'],**extra},auxiliary=[i for i in s['auxiliary'] if i not in declared])
            from studio import typed_component_inputs as original
            req=dict(req)
            for who in s['cast']:
                key='component-art-jobs@'+who
                rule=req[key]
                need(set(original.PLAN)<=set(rule.direct) and not set(original.SCENE).intersection(rule.direct),
                     'different component job plan inputs')
                req[key]=replace(rule,direct=(*rule.direct,*original.SCENE))
    faults=[];holds=[];rows=[];mapped={};bound={};versions=finishing_gate_versions();versions.update(OPT.GATES)
    def issue(code,role,detail,stage=None,hold=False):
        (holds if hold else faults).append(dict(code=code,role=role,stage=stage,detail=detail))
    for detail in OPT.profile_issues(p):issue('MIXED_RENDER_PROFILE','project',detail)
    forbidden=OPT.forbidden(render_mode)
    for i,os_ in outs.items():
        if set(x['kind'] for x in os_)&forbidden:issue('MIXED_RENDER_PROFILE','project','opposite production finishing artifact cannot enter this profile',i)
    for role,L in s['bindings'].items():
        if role not in req:issue('FOREIGN_ROLE',role,'role not in canonical scope');continue
        if not isinstance(L,list) or not L or len(set(L))!=len(L) or not all(ident(i) for i in L):
            issue('BAD_BINDING',role,'expected nonempty unique stage list');continue
        q=req[role]
        if not q.many and len(L)!=1:issue('MULTIPLE_STAGES',role,'singleton role has multiple stages')
        bound[role]=[]
        for i in L:
            if i not in by:issue('MISSING_STAGE',role,'bound stage absent',i);continue
            if i in mapped:issue('STAGE_REUSED',role,'already bound as '+mapped[i],i);continue
            mapped[i]=role;bound[role].append(i)
    from studio import blank_cel_contract as BC
    from finish import production_cels as CPC,cel_independent_observer as CIO
    # Conditional human signatures moved inside the exact current machine
    # gates. Structural policy parity still requires both signer roles.
    if not CPC.dispatch_policy(policy):issue('CONDITIONAL_DISPATCH_POLICY','cel-jobs','current exact machine gate and owner authorization mapping required')
    sg=policy.get('gates',{}).get(CIO.SEQ,{})
    if sg.get('cel-sequence-observation')!=CIO.SEQ_RULE or CIO.SEQ_REVIEW in sg or policy.get('human',{}).get(CIO.SEQ_REVIEW)!='reviewer':
        issue('CONDITIONAL_SEQUENCE_POLICY','cel-sequence','current exact machine gate and independent reviewer mapping required')
    blank=None
    if current_manifest is not None and any(not bound.get(k) for k in BC.PAINT_ONLY):
        try:
            checked=BC.proof(current_manifest,p,s,by,outs,root,policy)
            req=BC.adjusted(req);blank=checked
        except (Exception,SystemExit) as e:
            issue('LIVE_BLANK_SCOPE_UNPROVEN','cel-jobs','No current exact witnessed blank-only scope: '+str(e)[:220],hold=True)
    # Only the signed current manifest may resolve the read-only actor slices.
    # They never enter bindings, producer ownership, or the executable graph.
    actor_report=None
    if current_manifest is not None and len(s.get('local_plans',()))==1:
        from studio import typed_actor_view_roles as AVR
        if bound.get(AVR.TR.PACK):
            try:
                actor_report=AVR.checked(current_manifest,p,home,s,req)
            except (Exception,SystemExit):
                issue('UNPROVEN_CAST_SETTLEMENT',AVR.TR.PACK,'Current signed actor evidence or complete cast settlement unavailable.')
    if actor_report and any(st.get('run',[])[1:]==['studio/typed_pose_intake.py','typed-pose-amodal-intake'] for st in by.values()):
        from studio import typed_pose_projection as TPP
        try:
            packets=TPP.checked(current_manifest,p,home,s,req,stages=current_stages,policy=policy)
            s,bound,mapped,actor_report=_pose_audit(s,req,by,bound,mapped,local_ids,actor_report,packets)
        except (Exception,SystemExit):
            issue('UNPROVEN_TYPED_POSE_INTAKE','pose-amodal-packet',
                  'Complete signed current pose declarations, events and independent receipts required.')
    resolved=actor_report['roles'] if actor_report else {}
    for role in req:
        if not bound.get(role) and role not in resolved and not req[role].optional:
            issue('MISSING_ROLE',role,'canonical required role has no actual stage')
    if supplied_env:
        from world import supplied_background_projection as SBP
        chain=('supplied-background-donor-plate',*SBP.MODES)
        if any(bound.get(k) for k in chain):
            for k in chain:
                if not bound.get(k):issue('INCOMPLETE_SUPPLIED_CROSS_VIEW_CHAIN',k,'complete original-donor/independent target projection and observation chain required')
    force=('grounded-turn-force-work-order','grounded-turn-force-source-documents','grounded-turn-force-source-review','grounded-turn-force-authority')
    if any(bound.get(k) for k in force):
        for k in force:
            if not bound.get(k):issue('MISSING_TURN_FORCE_ROLE',k,'conditional measured turn authority chain is incomplete; native turn remains held',hold=True)
    for role in ordinary_prop_chain_missing(bound,render_mode):issue('MISSING_REQUIRED_PROP_EVIDENCE',role,'prop-aware production branch declared; full independent amodal/contact/force chain must exist')
    # The provider validators require their typed cast stages in the
    # original auxiliary roster. Classify those producers once for the
    # inventory only, after the full signed replay. Never hide a typed
    # output as untyped auxiliary data or bind it once per actor.
    shared=actor_report['shared_producers'] if actor_report else {}
    need(shared.keys()<=set(s['auxiliary']) and not shared.keys() & (mapped.keys()|local_ids),
         'foreign or reused shared provider stage')
    auxiliary=set(s['auxiliary'])-shared.keys()
    for i in auxiliary:
        if i not in by:issue('UNKNOWN_AUXILIARY','auxiliary','declared auxiliary stage missing',i)
        elif i in mapped:issue('STAGE_REUSED','auxiliary','required role cannot also be auxiliary',i)
        elif any(o['kind'] not in RAW for o in outs[i]):issue('AUXILIARY_BYPASS','auxiliary','typed production output cannot hide as auxiliary',i)
        elif not any(i in ancestors for j,ancestors in anc.items() if j in mapped):issue('ORPHAN_AUXILIARY','auxiliary','not an ancestor of any required stage',i)
    for i in set(by)-set(mapped)-auxiliary-local_ids-shared.keys():issue('UNBOUND_STAGE','project','executable stage unclassified',i)
    role_anc=closure(req,{i:set(v.direct+v.ancestors+v.any_direct+v.any_ancestors+v.guard_direct+v.per_request) for i,v in req.items()})
    def ids(role):
        if role in resolved:
            return AVR.evidence_ids(actor_report,role)
        return set(bound.get(role,[]))
    def required_inputs(role):return {i for d in role for i in ids(d)}
    # Independent reader stages must not be direct/transitive siblings of one
    # another. Their actual model/run identity checked by plan source gate.
    if ids('reader-first') and ids('reader-second'):
        for a in ids('reader-first'):
            for b in ids('reader-second'):
                if a in anc[b] or b in anc[a]:issue('READER_NOT_INDEPENDENT','plan','first and second reader depend on one another')
    from studio import character_raster_scope as CRS
    for fault in CRS.issues(p,s,by,outs,selected,guards,bound,
                            root=root,current_manifest=current_manifest):
        issue(**fault)
    from studio import provider_stage_requests as PS
    for role,why in PS.tool_faults(req,bound,by,outs,selected,home):
        issue('PROVIDER_TOOL_SCOPE',role,why)
    for role,why in PS.attestation_faults(req,bound,(by,outs,edges,anc,selected,guards),home):
        issue('PROVIDER_ATTESTATION_SCOPE',role,why)
    from studio import provider_preflight_stage as PF
    for role,why in PF.faults(req,bound,(by,outs,edges,anc,selected,guards),home):
        issue('PROVIDER_PREFLIGHT_SCOPE',role,why)
    from studio import provider_readiness_stage as RD
    for role,why in RD.faults(req,bound,(by,outs,edges,anc,selected,guards),home,scope=s if 'local_plans' in s else None):
        issue('PROVIDER_READINESS_SCOPE',role,why)
    from finish import art_execution as AE
    for role,why in AE.faults(req,bound,(by,outs,edges,anc,selected,guards),home,scope=s if 'local_plans' in s else None):
        issue('PROVIDER_ELIGIBILITY_SCOPE',role,why)
    from studio import provider_settlement_stage as PBS
    for role,why in PBS.faults(req,bound,(by,outs,edges,anc,selected,guards),home,scope=s if 'local_plans' in s else None):
        issue('PROVIDER_SETTLEMENT_SCOPE',role,why)
    from studio import provider_terminal_stage as PT
    for role,why in PT.faults(req,bound,(by,outs,edges,anc,selected,guards),home,scope=s if 'local_plans' in s else None):
        issue('PROVIDER_TERMINAL_SCOPE',role,why)
    from studio import art_executor_runtime as RT
    for role,why in RT.faults(req,bound,(by,outs,edges,anc,selected,guards),home,scope=s if 'local_plans' in s else None):
        issue('PROVIDER_START_SCOPE',role,why)
    from studio import provider_position as PP
    for role,why in PP.faults(req,bound,(by,outs,edges,anc,selected,guards),home):
        issue('PROVIDER_POSITION_SCOPE',role,why)
    for role,why in PS.request_faults(req,bound,(by,outs,edges,anc,selected,guards),home):
        issue('PROVIDER_REQUEST_SCOPE',role,why)
    for role,v in req.items():
        for i in bound.get(role,[]):
            st=by[i];o=outs[i];ks=Counter(x['kind'] for x in o);expected=dict(v.kinds)
            if st['department']!=v.department:issue('WRONG_DEPARTMENT',role,f"expected {v.department}, got {st['department']}",i)
            for k,n in expected.items():
                if ks[k]<n:issue('WRONG_OUTPUT_KIND',role,f'needs at least {n} {k}, found {ks[k]}',i)
                elif not v.many and ks[k]>n:issue('EXCESS_TYPED_OUTPUT',role,f'expected exactly {n} {k}, found {ks[k]}',i)
            for k in set(ks)-set(expected)-RAW:issue('FOREIGN_TYPED_OUTPUT',role,'undeclared typed output '+k,i)
            if (render_mode=='optical' and role.startswith('optical-') or role in OPT.SHARED_METRIC_ROLES) and v.mode=='supplied':
                if 'files' not in st:issue('OPTICAL_INPUT_NOT_GIVEN',role,'independent typed supplied input cannot be self-produced by consuming stage',i)
                elif any(Path(x['path']).suffix.lower()!=('.png' if x['kind'] in (OPT.OP.DELIVERY,OPT.O.DELIVERY,OPT.CA.DELIVERY) else '.json') for x in o):issue('OPTICAL_INPUT_FORMAT',role,'exact supplied optical source role path format required',i)
            if role=='renderer-runtime-observation' and ('files' not in st or any(Path(x['path']).suffix.lower()!='.json' for x in o)):issue('RUNTIME_OBSERVATION_NOT_GIVEN',role,'independently supplied runtime observation required',i)
            if v.mode=='source' and 'files' not in st:issue('SOURCE_NOT_GIVEN',role,'exact source must be declared file input',i)
            if v.mode in ('production','diagnostic') and 'run' not in st:issue('NO_EXECUTABLE_STAGE',role,'required generated evidence cannot be hand-registered source',i)
            if v.mode=='production' and st.get('diagnostic'):issue('DRAFT_ONLY_STAGE',role,'declared diagnostic output cannot enter production',i,hold=True)
            if v.mode=='diagnostic' and not st.get('diagnostic'):issue('PRIVATE_DIAGNOSTIC_NOT_FENCED',role,'private diagnostic branch must explicitly be draft-only',i)
            if v.rate is not None:
                for x in o:
                    if x['kind'] in expected and x['kind'] not in RAW and x['fps']!=v.rate:issue('RATE_SCOPE_MISMATCH',role,f'exact declared output fps {v.rate} required',i)
            elif (render_mode=='optical' or role in OPT.SHARED_METRIC_ROLES) and any(x['kind'] in OPT.SCOPED for x in o):
                for x in st.get('makes',[]):
                    if x['kind'] in OPT.SCOPED and (x.get('fps') not in s['rates'] or not isinstance(x.get('frames'),list) or len(x['frames'])!=2 or type(x['frames'][0]) is not int or x['frames'][0]!=x['frames'][1] or not x.get('shot')):
                        issue('OPTICAL_NATIVE_SCOPE',role,'exact declared rate, shot and inclusive native tick required',i)
            elif role in ('ordinary-prop-actor-frame-semantics','ordinary-prop-scene-visible-mask','ordinary-prop-scene-amodal-job','ordinary-prop-scene-amodal-mask','ordinary-prop-scene-empty-plate','ordinary-prop-scene-frame-acquisition','ordinary-prop-scene-frame-proof','ordinary-prop-amodal-job','ordinary-prop-amodal-acquisition','ordinary-prop-amodal-proof','face-hand-frame-proof','mouth-frame-proof','native-visible-acquisition','native-frame-observation','native-observed-mask','native-amodal-job','native-amodal-mask','native-observed-empty-plate') and (render_mode=='ordinary-prop' or any(x.get('fps') is not None for x in st.get('makes',[]))):
                for x in st.get('makes',[]):
                    if x.get('fps') not in s['rates'] or not isinstance(x.get('frames'),list) or len(x['frames'])!=2 or type(x['frames'][0]) is not int or x['frames'][1]!=x['frames'][0]+1 or not x.get('shot'):
                        issue('NATIVE_OBSERVATION_SCOPE',role,'exact per-native-tick shot and delivery rate required',i)
                    elif render_mode=='ordinary-prop' and (type(x.get('frame')) is not int or x['frame']<0 or x['frames'][0]!=x['frame']*(240//x['fps'])):issue('PROP_CLOCK_SCOPE',role,'exact native frame to tick grid required',i)
                if role=='native-frame-observation':
                    acqs=[v for dep,v in selected[i].values() if dep in ids('native-visible-acquisition')]
                    own=st['makes'][0]
                    selected_decl=[x for v in acqs for dep in by.values() for x in dep.get('makes',[]) if x['id']==v['id']]
                    if len(selected_decl)!=1 or any(selected_decl[0].get(k)!=own.get(k) for k in ('fps','shot','frames')):
                        issue('NATIVE_OBSERVATION_SCOPE',role,'exact one current matching rate/shot/tick acquisition required',i)
                    # Match actual declared per-frame proof producers rather
                    # than requiring a mask from some unrelated visible tick.
                    # Runtime frame gate independently requires every owed
                    # visible/amodal mask and the plate: absence is not a waiver.
                    ms=('native-observed-mask','native-amodal-mask','native-observed-empty-plate')
                    def mask_scope(x):return tuple(x.get(k) if k!='frames' else tuple(x.get(k) or []) for k in ('fps','shot','frames'))
                    match={maskrole:{dep for dep in ids(maskrole) if any(mask_scope(x)==mask_scope(own) for x in by[dep].get('makes',[]))} for maskrole in ms}
                    for maskrole in ms:
                        got={dep for dep,x in selected[i].values() if dep in ids(maskrole)}
                        if got!=match[maskrole]:issue('NATIVE_OBSERVATION_APPLICABILITY',role,'exact matching per-frame '+maskrole+' producers must be directly selected; no foreign tick or guard-only mask',i)
                    if len(match['native-observed-empty-plate'])!=1:issue('NATIVE_OBSERVATION_APPLICABILITY',role,'exact one independently sourced plate required for every frame',i)

            elif character_mode!='supplied' and role in ('background-plates','environment-props','supplied-background-donor-plate'):
                for x in st.get('makes',[]):
                    u=x.get('use',{})
                    if x.get('fps') not in s['rates'] or u.get('rate')!=str(x.get('fps')) or x.get('frames')!=[u.get('i'),u.get('i')] or x.get('frame')!=u.get('frame') or x.get('shot')!=u.get('shot'):
                        issue('NATIVE_ENVIRONMENT_SOURCE_SCOPE',role,'exact per-use native source view/tick/rate required',i)
            elif any(x['fps'] is not None and x['kind'] in expected and x['kind'] not in RAW for x in o):
                issue('GLOBAL_ROLE_RATE_NARROWED',role,'shared all-rate artifact must not be declared one rate only; actual gates verify entire rate set',i)
            if role==OPT.SSV.KIND or (role==OPT.SSV.INTENT and character_mode!='supplied'):
                own=st.get('makes',[{}])[0];scope=lambda x:(x.get('fps'),x.get('shot'),x.get('frames'))
                for _,x in selected[i].values():
                    if x['kind'] in (OPT.N.KIND,OPT.L.KIND,OPT.SSR.KIND):
                        dep=by.get(_,{});decls=[z for z in dep.get('makes',[]) if z.get('id')==x['id']]
                        if len(decls)!=1 or scope(decls[0])!=scope(own):issue('SHADOW_NATIVE_SCOPE',role,'physical light/depth from another native frame',i)
                if character_mode!='supplied':
                    if role==OPT.SSV.INTENT:
                        pair=[sid for sid in ids(OPT.SSV.KIND) if own.get('id') in selected[sid]]
                        if len(pair)!=1 or by[pair[0]].get('inputs')!=[*st.get('inputs',[]),own.get('id')]:
                            issue('SHADOW_REQUEST_SCOPE',role,'exactly one matching shadow proof required for the current request',i)
                    elif not st.get('inputs') or st['inputs'][-1] not in selected[i] or selected[i][st['inputs'][-1]][1]['kind']!=OPT.SSR.KIND:
                        issue('SHADOW_REQUEST_SCOPE',role,'current native shadow request required',i)
            # Exact predecessor requirements and anti-cycle/dependency ancestry.
            missing=_missing_inputs(role,v,req,s,character_mode,edges[i],ids)
            if missing:issue('MISSING_DIRECT_INPUT',role,'missing direct required stages: '+', '.join(sorted(missing)),i)
            # Exact optional source ambient proof is a single role group.
            # If a current request is supplied to the project and a source
            # sound stage supports the group, it cannot select only some of
            # the air/source fields. No draft SAR result substitutes for them.
            if role in ('sound-editorial','sound-procurement','reviewed-sfx-binding'):
                ambient_roles=('air-spec','air-tracks','ambient-response-request')
                present={k for k in ambient_roles if ids(k)&edges[i]}
                if ids('ambient-response-request'):
                    if present!=set(ambient_roles):issue('PARTIAL_AMBIENT_SOUND_SCOPE',role,'exact current air spec/tracks and source ambient request required together',i)
                    for ar in present:
                        if not any(dep in ids(ar) for dep,x in selected[i].values()):issue('AMBIENT_SOUND_GUARD_ONLY',role,'source ambient evidence must be directly selected: '+ar,i)
            missing=required_inputs(v.ancestors)-anc[i]
            if missing:issue('MISSING_ANCESTRY',role,'missing upstream required stages: '+', '.join(sorted(missing)),i)
            for other in v.any_ancestors:
                if ids(other) and not (anc[i]&ids(other)):issue('MISSING_SCOPED_ANCESTRY',role,'at least one upstream '+other+' stage required',i)
            for other in v.any_direct:
                if role=='native-frame-observation' and other in ('native-observed-mask','native-amodal-mask','native-observed-empty-plate'):continue
                if ids(other) and not (edges[i]&ids(other)):issue('MISSING_DIRECT_SCOPED_INPUT',role,'at least one exact direct '+other+' stage required',i)
            invalid=[j for j in anc[i] if j in mapped and role in role_anc[mapped[j]]]
            if invalid:issue('REVERSED_REQUIRED_DEPENDENCY',role,'depends on its own downstream result: '+', '.join(sorted(invalid)),i)
            if v.mode=='production':
                bad=[j for j in anc[i] if by[j].get('diagnostic')]
                if bad:issue('DRAFT_ANCESTRY',role,'production depends on draft branch: '+', '.join(sorted(bad)),i,hold=True)
            if role=='sound-worker':
                names={Path(x['path']).name for x in o if x['kind']==pcm_kind}
                if names!={'effects.wav','voice.wav','mix.wav'}:issue('SOUND_STEM_SCOPE',role,'three exact effects/voice/mix PCM output filenames required',i)
            # Selecting only a raw receipt from a typed predecessor is not
            # a valid dependency. Require that role's primary artifact(s), with
            # explicit narrow sound-worker subset only for strict mux/final.
            for pred in v.direct+v.any_direct:
                for j in ids(pred)&edges[i]:
                    have=Counter(o['kind'] for dep,o in selected[i].values() if dep==j)
                    needk=dict(req[pred].kinds)
                    if role in SEAT_DIAGNOSTIC_ROLES and pred in ('seat-diagnostic-stage','seat-diagnostic-motion'):
                        # Exact primary semantic role; exact receipt is the
                        # immutable nonsemantic sibling guard, never selected.
                        needk={k:n for k,n in needk.items() if k!='report'}
                        extra=[o for dep,o in guards[i].values() if dep==j and o['kind']=='report']
                        if len(extra)!=1 or have['report']:issue('SEAT_EXACT_RECEIPT_GUARD',role,'exact same-stage diagnostic receipt must remain a guard only',i)
                    if pred=='sound-worker' and v.exact_parent_kinds is not None:needk={pcm_kind:1,report_kind:1}
                    for k,n in needk.items():
                        if have[k]<n:issue('REQUIRED_ARTIFACT_SELECTION',role,f'{j}: selected {have[k]} {k}, requires {n}',i)
                    if pred=='sound-worker' and v.exact_parent_kinds is not None:
                        pcm=[Path(o['path']).name for dep,o in selected[i].values() if dep==j and o['kind']==pcm_kind]
                        if pcm!=['mix.wav'] and 'inputs' in st:issue('WRONG_MUX_PCM',role,'exact selected PCM must be mix.wav, not effects/voice siblings',i)
            for pred in v.guard_direct:
                for j in ids(pred)&edges[i]:
                    have=Counter(o['kind'] for dep,o in guards[i].values() if dep==j)
                    wrong=[o['id'] for dep,o in selected[i].values() if dep==j]
                    for k,n in dict(req[pred].kinds).items():
                        if have[k]!=n or wrong:issue('EXACT_GUARD_ROLE_REQUIRED',role,f'{j}: exact independently approved {k} must be guard-only; cannot omit or select as source',i)
            if role=='render-candidate' and len([o for _,o in guards[i].values() if o['kind']=='bloodshot-backend'])!=1:
                issue('EXACT_GUARD_ROLE_REQUIRED',role,'exactly one selected-scope isolated backend guard required',i)
            if role in SEAT_DIAGNOSTIC_ROLES:
                if len(s['cast'])!=1:issue('SEAT_SCOPE_UNSUPPORTED',role,'current finite seating solver supports exactly one source actor; no guessed coupled posture',i,hold=True)
                if not seat_diagnostic_shape(role,st,selected[i]):issue('SEAT_EXACT_DIAGNOSTIC_SCOPE',role,'exact draft seat diagnostic declaration, verified selected role IDs and recipe required',i)
                # Optional predecessor roles are optional only when the
                # whole lane is absent. A declared proof/work cannot swap in
                # a production stage or arbitrary same-kind input instead.
                for pred in (p for p in v.direct if p in SEAT_DIAGNOSTIC_ROLES):
                    primary={'seat-diagnostic-stage':'stage','seat-diagnostic-motion':'motion'}.get(pred,pred)
                    found=[o for dep,o in selected[i].values() if dep in ids(pred) and o['kind']==primary]
                    if len(found)!=1 or len(ids(pred))!=1:issue('SEAT_MISSING_EXACT_DIAGNOSTIC_PREDECESSOR',role,'exact distinct canonical draft '+pred+' predecessor required',i)
                allowed_siblings={j for q in ('seat-diagnostic-stage','seat-diagnostic-motion') for j in ids(q)}
                if any(o['kind']!='code' and (o['kind']!='report' or dep not in allowed_siblings) for dep,o in guards[i].values()):
                    issue('SEAT_FOREIGN_GUARD',role,'only exact selected diagnostic worker receipt siblings may guard this route',i)
            # Qualification is not a new body/source input role. It is an
            # independent, exact scoped non-semantic guard; only frontier
            # consumers declare it directly. Farther descendants inherit its
            # immutable dependency without changing their selected-role APIs.
            forcekind='grounded-turn-force-authority'
            if any(o['kind']==forcekind for _,o in selected[i].values()):
                issue('TURN_FORCE_SEMANTIC_SUBSTITUTION',role,'specific measured authority cannot supply selected body, source or motion evidence',i)
            if any(o['kind']==forcekind for _,o in guards[i].values()) and forcekind not in v.guard_direct:
                issue('TURN_FORCE_FOREIGN_GUARD',role,'direct measured turn authority guard only on exact canonical consumer frontier',i)
            if role in ('grounded-turn-force-work-order','grounded-turn-force-diagnostic-work-order'):
                # Inline F3 needs every current scene rig. Calibration/trace
                # fields are owed only for actual turning actions; the live
                # GTRF worker independently derives that strict subset.
                from motion import grounded_turn_force_authority as TF
                direct_rows=[(dep,o) for dep,o in selected[i].values() if o['kind']!='code']
                actual=Counter(o['kind'] for _,o in direct_rows)
                count=actual.pop('skeleton',0)
                expected_force=Counter({'plan-2':1,'metric-layout':1,'stage':1,'motion':1,'data':1})
                if role==TF.DIAG_WORK:expected_force['grounded-turn-proof']=1
                actor_rigs={mapped.get(dep,'') for dep,o in direct_rows if o['kind']=='skeleton'}
                actors={q.split('@',1)[1] for q in actor_rigs if q.startswith('skeleton@')}
                actual_guard=[(dep,o) for dep,o in guards[i].values() if o['kind']!='code']
                expected_arts={'articulation@'+a for a in actors} if role==TF.WORK else set()
                if (actual!=expected_force or not count or count!=len(actors) or actors!=set(s['cast'])
                       or len(actual_guard)!=len(expected_arts)
                       or {mapped.get(dep,'') for dep,o in actual_guard}!=expected_arts
                       or any(o['kind']!='articulation' for _,o in actual_guard)):
                    issue('TURN_FORCE_EXACT_RIG_SCOPE',role,'requires exact full-scene rig roster for F3 and matching articulation guards, no foreign roles',i)
            if role=='grounded-turn-force-source-review':
                direct_rows=[(dep,o) for dep,o in selected[i].values() if o['kind']!='code']
                if (len([o for _,o in direct_rows if o['kind']=='grounded-turn-force-work-order'])!=1
                        or not any(o['kind']=='data' for _,o in direct_rows)
                        or any(o['kind'] not in ('grounded-turn-force-work-order','data') or (o['kind']=='data' and dep not in ids('grounded-turn-force-source-documents')) for dep,o in direct_rows)
                        or any(o['kind']!='code' for _,o in guards[i].values())):
                    issue('TURN_FORCE_EXACT_MEASUREMENT_SCOPE',role,'exact current work and original source-only measurement documents required',i)
            if role=='layer-ledger':
                cnt=Counter(o['kind'] for _,o in selected[i].values() if o['kind']!='code')
                if cnt['renderrequest']!=1 or not cnt['bloodshot-raster'] or set(cnt)!={'renderrequest','bloodshot-raster'}:
                    issue('EXACT_ARTIFACT_PARENT_SCOPE',role,'ledger requires exact request and all individually registered raster artifacts; no sibling source or draft plans',i,hold=True)
            if role=='series-research-continuity':
                expect=ids('series-research')|ids('prior-series-research');actual=[(dep,o) for dep,o in selected[i].values() if o['kind']!='code']
                if len(expect) not in (1,2) or {dep for dep,_ in actual}!=expect or len(actual)!=len(expect) or any(o['kind']!='series-research' for _,o in actual):issue('SERIES_HISTORY_SCOPE',role,'exact current and explicitly declared immediate prior research only; gate verifies actual chapter horizon',i,hold=True)
            if v.exact_parent_kinds is not None:
                direct_outputs=[x for _,x in selected[i].values()]
                # Current runner sends all outputs of need stages as parents.
                # Only code closure extras usable for strict mux/final roles.
                actual=Counter(x['kind'] for x in direct_outputs if x['kind']!='code')
                want=dict(v.exact_parent_kinds)
                if role=='renderer-profile-recommendation' and actual.get('prop-render-work'):
                    want['prop-render-work']=1
                    if not all(dep in ids('prop-render-work') for dep,x in selected[i].values() if x['kind']=='prop-render-work'):issue('RENDERER_ADVICE_PROP_SCOPE',role,'optional native prop work must be current canonical prop-render-work',i)
                if role=='finite-world-occlusion-candidate' and ids('world-geometry-role-candidate'):want['world-geometry-role-candidate']=1
                if character_mode!='supplied' and role in ('optical-environment-layer','optical-environment-measurement','optical-environment-measurement-intent'):
                    is_prop=st.get('makes',[{}])[0].get('logical')!=OPT.EV.BACKGROUND
                    selected_pr=[dep for dep,z in selected[i].values() if z['kind']=='prop-raster-request-set']
                    if is_prop:
                        want['prop-raster-request-set']=1
                        if len(selected_pr)!=1 or selected_pr[0] not in ids('prop-raster-request-set'):issue('EXACT_PROP_FACE_SOURCE_REQUEST',role,'native prop face requires exact selected current prop raster work set',i)
                    elif selected_pr:issue('FOREIGN_PROP_FACE_SOURCE_REQUEST',role,'background cannot select prop-specific source request',i)
                if actual!=want:issue('EXACT_ARTIFACT_PARENT_SCOPE',role,f'selected/legacy stage-wide parents {dict(actual)} != exact typed gate parents {want}; select exact artifact IDs without omitting required guards',i,hold=True)
            if render_mode=='ordinary-prop':
                from render import ordinary_prop_scene_bridge as SB,ordinary_prop_actor_semantics as AS,ordinary_prop_amodal as PA,ordinary_prop_visual_story_review as VS
                from film import ordinary_prop_master as PM,ordinary_prop_playback as PB
                direct_rec={x['id']:(None,x) for _,x in selected[i].values() if x['kind']!='code'}
                guard_k=Counter(x['kind'] for _,x in guards[i].values() if x['kind']!='code')
                selected_ids=list(direct_rec)
                try:
                    if role in SB.MODES:
                        SB.groups(direct_rec,selected_ids,role)
                        need(guard_k==(Counter({AS.SEQUENCE:1,VS.REVIEW:1}) if role==SB.RENDERED else Counter()),'exact final visual actor/story guards')
                    elif role in AS.MODES:AS.grouped(direct_rec,selected_ids,role);need(not guard_k,'no foreign actor proof guards')
                    elif role==VS.JOB:VS.job_roles(direct_rec,selected_ids);need(guard_k==Counter({AS.SEQUENCE:1}),'exact actor sequence guard')
                    elif role.startswith(tuple(x+'@' for x in PB.MODES)):
                        mode=role.split('@',1)[0];z=PB.roles(direct_rec,selected_ids,mode)
                        need(not guard_k and all(direct_rec[z[k]][1]['fps']==v.rate for k in ('master','decoded','intent','job','review') if k in z),'exact independent same-rate playback and owner order roles')
                    elif role.startswith(tuple(x+'@' for x in PM.MODES)):
                        mode=role.split('@',1)[0];z=PM.roles(direct_rec,selected_ids,mode)
                        need(all(direct_rec[z[k]][1]['fps']==v.rate for k in ('clip','intent','master') if k in z),'foreign native master rate')
                        extra=[(dep,x) for dep,x in guards[i].values() if x['kind']!='code']
                        snd=next(dep for dep,x in selected[i].values() if x['id']==z['report'])
                        need(not extra or (all(dep==snd for dep,x in extra) and {Path(x['path']).name for dep,x in extra} in ({'effects.wav','voice.wav'},{'effects.wav','voice.wav','soundtrack.json'})),'only full exact sound siblings may guard mixed master')
                except (ValueError,TypeError,KeyError,StopIteration):issue('PROP_EXACT_SOURCE_SCOPE',role,'current independent typed roles or exact same-rate guards differ',i)
                # Every per-frame successor must use its own acquisition/tick,
                # not a different rate/frame from the right artifact kind.
                own=st.get('makes',[{}])[0]
                scoped={SB.ACQ,SB.FRAME,AS.FRAME,PA.JOB,PA.ACQ,PA.PROOF,'ordinary-prop-scene-visible-mask','ordinary-prop-scene-amodal-job','ordinary-prop-scene-amodal-mask','ordinary-prop-scene-empty-plate'}
                if role in scoped:
                    for dep,x in selected[i].values():
                        if x['kind'] not in scoped:continue
                        src=next((o for o in by[dep].get('makes',[]) if o['id']==x['id']),{})
                        if any(src.get(k)!=own.get(k) for k in ('fps','shot','frame','frames')):
                            issue('PROP_CLOCK_SCOPE',role,'selected proof is from another delivery frame/shot/tick',i)
                        elif role in (PA.ACQ,PA.PROOF,'ordinary-prop-scene-amodal-mask') and src.get('logical') is not None and src.get('logical')!=own.get('logical'):
                            issue('PROP_LOGICAL_SCOPE',role,'selected proof is for a different logical part/prop',i)
            if role in ('ordinary-auxiliary-recipe','ordinary-auxiliary-paint'):
                from render import ordinary_auxiliary as OA
                try:OA.role_set([x['kind'] for _,x in selected[i].values() if x['kind']!='code'],role)
                except (ValueError,TypeError,KeyError):issue('ORDINARY_AUXILIARY_SOURCE_ROLES',role,'exact ordinary source and optional current independent depth proof roles required',i)
            if render_mode=='optical' or role in OPT.SHARED_METRIC_ROLES:
                typed=[x['kind'] for _,x in selected[i].values() if x['kind']!='code']
                # Exact declared optical stages must match the shipped role order.
                try:ok=OPT.exact_roles(role,typed,native=character_mode!='supplied')
                except (ValueError,TypeError,KeyError):ok=False
                if not ok:issue('OPTICAL_SELECTED_ROLE_ORDER',role,'selected optical typed parent roster/order differs from actual worker',i)
                if OPT.coordinator(role,native=character_mode!='supplied'):
                    noncode=OPT.unexpected_guards(role,selected[i],guards[i],native=character_mode!='supplied')
                    if noncode:issue('OPTICAL_NONCODE_GUARD',role,'optical worker guard scope exceeds exact allowed implementation/source sibling roles',i)
                # Unsupported measurement branches have no trusted creator; a
                # library or raw files are not executable production evidence.
                if set(expected)&OPT.UNBUILT:issue('OPTICAL_MEASUREMENT_PROOF_HELD',role,'exact numeric/import writer is not independent approved physical depth/visual evidence; actual enrolled observation remains held',i,hold=True)
                if role in ('optical-actor-coverage','optical-actor-depth','optical-occlusion','optical-actor-coverage-intent','optical-actor-depth-intent') and v.mode!='supplied':
                    rr=[mapped.get(dep) for dep,x in selected[i].values() if x['kind']=='bloodshot-raster']
                    if any(r not in ('actor-raster','transparent-raster') for r in rr):issue('OPTICAL_ACTOR_RASTER_ROLE',role,'only exact actor or transparent returned-cel raster, not receiver/effect',i)
            if supplied_env:
                from world import supplied_background_adoption as SBA,supplied_background_projection as SBP,supplied_background_frame_proof as SBFP
                from studio import native_environment_contract as NEC
                typed=[(mapped.get(dep),x['kind']) for dep,x in selected[i].values() if x['kind']!='code']
                if role==SBA.SOURCE and ('files' not in st or any(Path(x['path']).suffix.lower()!='.png' for x in o)):
                    issue('SUPPLIED_BACKGROUND_SOURCE_ROOT',role,'exact original declared PNG root required',i)
                if role in (SBA.REQUEST,SBA.OBS,SBA.ADOPT,*SBP.MODES):
                    want={SBA.REQUEST:[SBA.SOURCE,'environment-art-work-orders'],SBA.OBS:[SBA.REQUEST,SBA.SOURCE,'environment-art-work-orders'],SBA.ADOPT:[SBA.OBS,SBA.REQUEST,SBA.SOURCE,'environment-art-work-orders'],SBP.REQUEST:['supplied-background-donor-plate','environment-art-work-orders'],SBP.CANDIDATE:[SBP.REQUEST,'supplied-background-donor-plate','environment-art-work-orders'],SBP.OBS:[SBP.CANDIDATE,SBP.REQUEST,'supplied-background-donor-plate','environment-art-work-orders']}[role]
                    if [rr for rr,_ in typed]!=want:issue('SUPPLIED_BACKGROUND_EXACT_SOURCE_CHAIN',role,'exact ordered canonical source/independent observation predecessor required',i)
                if role in ('background-plates','supplied-background-donor-plate'):
                    cmd=st.get('run',[]);mode=cmd[2] if len(cmd)==3 else None
                    refs=([SBA.ADOPT,SBA.OBS,SBA.REQUEST,SBA.SOURCE] if mode==SBA.PLATE else [SBP.OBS,SBP.CANDIDATE,SBP.REQUEST,'supplied-background-donor-plate'] if mode==SBP.PLATE else [])+['environment-art-work-orders','background-layout','motion','camera','picture']
                    if not NEC.supplied_plate_roles(mode,[k for _,k in typed]) or [rr for rr,_ in typed]!=refs:
                        issue('SUPPLIED_BACKGROUND_EXACT_TARGET_ROLES',role,'exact current same-view adopted or independently projected target selected roles required',i)
                if role in ('background-raster','native-observed-empty-plate','optical-plate') and [rr for rr,k in typed if k=='plate'] not in (['background-plates'],['supplied-background-donor-plate']):
                    issue('SUPPLIED_BACKGROUND_SOURCE_RASTER_ROLE',role,'one exact selected current catalogue plate required, no foreign donor or provider substitution',i)
                if role==SBFP.KIND:
                    try:mode=SBFP.roles([k for _,k in typed]);valid=mode==render_mode
                    except (ValueError,TypeError,KeyError):valid=False
                    if not valid:issue('SUPPLIED_BACKGROUND_FINAL_FRAME_ROLES',role,'exact all-rate target source, ordered layers, renderer and native independent occlusion roles required',i)
                if role in ('background-plates','supplied-background-donor-plate',SBA.REQUEST,SBA.OBS,SBA.ADOPT,*SBP.MODES,SBFP.KIND) and any(x['kind']!='code' for _,x in guards[i].values()):
                    issue('SUPPLIED_BACKGROUND_FOREIGN_GUARD',role,'selected actual source/observation/renderer evidence cannot be guard-only',i)
            if role=='source':
                have={x.get('hash') for x in o}
                if s['source_sha256'] not in have:issue('SOURCE_PIN_MISMATCH',role,'declared source asset SHA does not match independent source scope',i)
            if 'run'in st:
                command=st['run'][1]
                worker=(root/st.get('cwd','.')/command.replace('{root}',str(root))).resolve()
                if not worker.is_file() or worker.suffix!='.py' or not (worker==root or root in worker.parents or worker==home or home in worker.parents):
                    issue('WORKER_PATH_UNRESOLVED',role,'no actual existing declared Python stage entrypoint',i,hold=True)
                coordinator=None
                if expected_coordinator(role,sound_mode,s['audio_mode'],character_mode,s['source_mode'],render_mode,environment_mode) is not None:
                    from studio import run as RUN
                    try:coordinator=RUN.coordinator_mode(st)
                    except ValueError as e:issue('COORDINATOR_MODE_INVALID',role,str(e),i)
                    want=expected_coordinator(role,sound_mode,s['audio_mode'],character_mode,s['source_mode'],render_mode,environment_mode)
                    if coordinator not in (want if isinstance(want,tuple) else (want,)):issue('COORDINATOR_WORKER_REQUIRED',role,'exact in-process coordinator mode '+str(want)+' required; subprocess cannot reconstruct witnesses',i)
                if worker.is_file() and worker.suffix=='.py' and coordinator is None:
                    try:
                        syntax=ast.parse(worker.read_text())
                        entry=any(isinstance(x,ast.If) and any(isinstance(z,ast.Name) and z.id=='__name__' for z in ast.walk(x.test)) and any(isinstance(z,ast.Constant) and z.value=='__main__' for z in ast.walk(x.test)) for x in syntax.body)
                        # Older scripts execute argv processing at top level;
                        # require actual explicit entry rather than assuming
                        # a library with functions is an executable producer.
                        direct_argv=any(isinstance(z,ast.Attribute) and isinstance(z.value,ast.Name) and z.value.id=='sys' and z.attr=='argv' for x in syntax.body if not isinstance(x,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) for z in ast.walk(x))
                        if not(entry or direct_argv):issue('WORKER_ENTRY_NOT_PROVEN',role,'existing module has no declared CLI entry; not evidence of an executable worker',i,hold=True)
                    except (OSError,SyntaxError,UnicodeError):issue('WORKER_ENTRY_NOT_PROVEN',role,'cannot parse worker entrypoint',i,hold=True)
                if v.workers:
                    allowed={(root/x).resolve() for x in v.workers}
                    if worker not in allowed:issue('WORKER_CONTRACT_UNRECOGNIZED',role,'declared entrypoint not in known canonical worker set',i,hold=True)
                else:issue('WORKER_CONTRACT_HELD',role,'no independently established executable worker contract for required role; do not invent one',i,hold=True)
            for k in expected:
                if k in policy.get('raw',[]):
                    if k not in RAW:issue('RAW_GATE_BYPASS',role,'protected production kind declared raw '+k,i)
                    continue
                g=policy.get('gates',{}).get(k)
                if not isinstance(g,dict) or not g:
                    issue('KIND_GATE_MISSING',role,'current policy lacks gate requirements for '+k,i,hold=True);continue
                for gate in GATE_FLOOR.get(k,set())-set(g):issue('REQUIRED_GATE_MISSING',role,f'{k}:{gate} missing from policy',i,hold=True)
                for gate,rv in g.items():
                    if not isinstance(rv,str) or not rv or rv.startswith('not-'):issue('REQUIRED_GATE_NOT_BUILT',role,f'{k}:{gate} {rv}',i,hold=True)
                    elif gate in versions.get(k,{}) and rv!=versions[k][gate]:issue('STALE_GATE_VERSION',role,f'{k}:{gate} requires current {versions[k][gate]}, got {rv}',i,hold=True)
                    if gate in OWNER_FLOOR and policy.get('human',{}).get(gate)!='owner':issue('OWNER_GATE_BYPASS',role,f'{k}:{gate} no current required owner role',i)
                    elif gate in REVIEWER_FLOOR and policy.get('human',{}).get(gate)!='reviewer':issue('REVIEWER_GATE_BYPASS',role,f'{k}:{gate} no current independent reviewer role',i)
                    elif gate not in policy.get('human',{}) and not routes.get(k,{}).get(gate):issue('MACHINE_ROUTE_MISSING',role,f'{k}:{gate} no actual route',i,hold=True)
            rows.append(dict(role=role,stage=i,department=v.department,mode=v.mode,rate=v.rate,outputs=o,declared_needs=st.get('needs',[]),selected_inputs=list(selected[i]),guard_inputs=list(guards[i])))
    if render_mode=='optical':
        # Exact source frame declaration joins, independent of arbitrary IDs.
        # Actual native count still belongs to RW.roster in registered gates.
        def declared(dep,aid):
            return next((x for x in by[dep].get('makes',[]) if x['id']==aid),{})
        def tick(x):
            f=x.get('frames')
            return (x.get('fps'),x.get('shot'),f[0]) if isinstance(f,list) and len(f)==2 and type(f[0]) is int and f[0]==f[1] else None
        def scoped_selected(i,k):
            return [tick(declared(dep,x['id'])) for dep,x in selected[i].values() if x['kind']==k]
        for i in ids('optical-calibrated-pose-view'):
            own=by[i]['makes'][0];jobs=[declared(dep,x['id']) for dep,x in selected[i].values() if x['kind']==OPT.CA.JOB]
            if len(jobs)!=1 or any(jobs[0].get(k)!=own.get(k) for k in ('fps','shot','frames','logical','view')):
                issue('OPTICAL_CALIBRATED_VIEW_SCOPE','optical-calibrated-pose-view','acquired view must match exact current native posed camera work order',i)
        for i in ids('optical-actor-reference'):
            own=by[i]['makes'][0];views=[declared(dep,x['id']) for dep,x in selected[i].values() if x['kind']==OPT.CA.VIEW]
            if len(views)<2 or len({v.get('view') for v in views})!=len(views) or any(any(v.get(k)!=own.get(k) for k in ('fps','shot','frames','logical')) for v in views):
                issue('OPTICAL_CALIBRATED_VIEW_SCOPE','optical-actor-reference','reference requires distinct actual calibrated views of the exact same held pose/time and logical part',i)
        for role,kinds in (
            ('optical-source-frame',(OPT.N.KIND,)),('optical-frame-attestation',(OPT.N.KIND,OPT.L.KIND,OPT.OP.RAW)),('optical-physical-light-intent',(OPT.N.KIND,OPT.EV.KIND,OPT.CA.REF)),('optical-physical-light-proof',(OPT.N.KIND,OPT.EV.KIND,OPT.CA.REF,'optical-physical-light-request')),('optical-environment-measurement',(OPT.EV.RAW_KIND,)),
            ('optical-environment-observation',(OPT.EV.RAW_KIND,OPT.EV.OBS_KIND)),
            ('optical-actor-depth',(OPT.N.COVER,)),('optical-occlusion',(OPT.EV.KIND,OPT.N.COVER,OPT.N.DEPTH))):
            for i in ids(role):
                if role in ('optical-physical-light-intent','optical-frame-attestation') and character_mode=='supplied':continue
                own=tick(by[i]['makes'][0]) if by[i].get('makes') else None
                if own is None or any(x!=own for k in kinds for x in scoped_selected(i,k)):
                    issue('OPTICAL_FRAME_PARENT_SCOPE',role,'selected optical source/measurement belongs to another exact rate/shot/native tick',i)
        for i in ids('optical-source-proof'):
            raw=scoped_selected(i,OPT.OP.RAW);noc=scoped_selected(i,OPT.N.KIND);light=scoped_selected(i,OPT.L.KIND)
            if character_mode!='supplied' and raw!=scoped_selected(i,OPT.FR.KIND):issue('OPTICAL_FRAME_ROSTER_SCOPE','optical-source-proof','exact ordered request for every native source frame',i)
            if None in raw or raw!=noc or raw!=light or len({(x[0],x[2]) for x in raw if x})!=len(raw) or {x[0] for x in raw if x}!=set(s['rates']) or raw!=sorted(raw,key=lambda x:(x[0],x[2])):
                issue('OPTICAL_FRAME_ROSTER_SCOPE','optical-source-proof','one ordered occlusion per unique declared native frame, every requested rate',i)
            # Every declared raw/source and NOC must actually be selected,
            # not only present as an omitted sibling or another attempt.
            for k in ('optical-source-frame','optical-occlusion','optical-physical-light-proof',*(('optical-frame-attestation',) if character_mode!='supplied' else ())):
                owed={x['id'] for j in ids(k) for x in outs[j] if x['kind'] in dict(req[k].kinds)}
                if not owed<=set(selected[i]):issue('OPTICAL_FRAME_ROSTER_SCOPE','optical-source-proof','unselected declared per-frame source evidence',i)
        for i in ids('optical-parts'):
            source_ticks={tick(by[j]['makes'][0]) for j in ids('optical-source-frame')};plate_ticks=scoped_selected(i,OPT.O.PLATE)
            if None in source_ticks or set(plate_ticks)!=source_ticks or len(plate_ticks)!=len(source_ticks):
                issue('OPTICAL_PLATE_ROSTER_SCOPE','optical-parts','exact actor-free plate for each declared optical frame, no reused other camera/tick',i)
            clip_rates=[declared(dep,x['id']).get('fps') for dep,x in selected[i].values() if x['kind']==OPT.O.VIDEO]
            if sorted(clip_rates)!=s['rates']:issue('OPTICAL_CLIP_ROSTER_SCOPE','optical-parts','one exact visual-only clip per requested rate',i)
    if character_mode!='supplied':
        for q in native_metric_request_links(by,selected,bound):issue(q['code'],q['role'],q['detail'],q['stage'])
        for q in native_camera_request_links(by,selected,bound):issue(q['code'],q['role'],q['detail'],q['stage'])
        for q in native_view_request_links(by,selected,bound):issue(q['code'],q['role'],q['detail'],q['stage'])
        for q in native_reference_request_links(by,selected,bound):issue(q['code'],q['role'],q['detail'],q['stage'])
        if render_mode=='optical':
            for q in native_frame_attestation_links(by,selected,bound):issue(q['code'],q['role'],q['detail'],q['stage'])
    # Scoped attempts may be parallel and each exact return uses only its own
    # evidence. But no declared raw/evidence branch may silently disappear.
    for upstream,downstream in (
        *((('art-'+k,'art-provider-request') for k in ('provider-executable','provider-config','provider-command','provider-model'))),
        *((('art-'+k,'art-preflight') for k in ('provider-auth-attestation','provider-billing-attestation','provider-quota-attestation'))),
        ('art-studio-readiness','art-readiness'),('art-budget','art-authorization'),('art-preflight','art-authorization'),('art-readiness','art-authorization'),('art-ledger','art-authorization'),
        ('art-provider-request','art-authorization'),('art-executor-attestation','art-started'),('art-authorization','art-terminal-content'),('art-started','art-terminal'),('art-terminal-content','art-settlement'),('art-terminal','art-charge'),('art-billing-record','art-billing-source'),('art-billing-source','art-charge'),('art-charge','art-settlement'),('art-settlement','cel-raw'),('cel-raw','cel-delivery'),('cel-delivery','cel-painted'),*((('renderer-executable','optical-execution'),('optical-backend','optical-execution'),('optical-source-delivery','optical-source-frame'),('optical-source-frame','optical-source-proof'),('optical-frame-attestation','optical-source-proof'),('optical-occlusion','optical-source-proof'),('optical-environment-package-intent','optical-environment-package'),('optical-environment-measurement-intent','optical-environment-measurement'),('optical-actor-coverage-intent','optical-actor-coverage'),('optical-actor-depth-intent','optical-actor-depth'),('optical-mask-delivery','optical-mask'),('optical-mask','optical-parts'),('optical-plate-intent','optical-plate'),('optical-plate','optical-parts'),('optical-review-intent','optical-review'),('optical-review','optical-qualification')) if render_mode=='optical' else (('renderer-executable','ordinary-prop-backend'),('ordinary-prop-backend','ordinary-prop-render-candidate'),('ordinary-prop-render-candidate','ordinary-prop-rendered'),('ordinary-prop-actor-sequence-semantics','ordinary-prop-rendered'),('ordinary-prop-visual-story-review','ordinary-prop-rendered')) if render_mode=='ordinary-prop' else (('renderer-executable','renderer-backend'),('renderer-backend','render-candidate')))):
        for j in ids(upstream):
            if not any(j in anc[i] for i in ids(downstream)):issue('UNCONSUMED_PRODUCTION_EVIDENCE',upstream,'declared production artifact branch never reaches '+downstream,j)
    if supplied_env:
        from world import supplied_background_adoption as SBA,supplied_background_projection as SBP
        chains=((SBA.SOURCE,SBA.REQUEST),(SBA.REQUEST,SBA.OBS),(SBA.OBS,SBA.ADOPT),(SBA.ADOPT,('background-plates','supplied-background-donor-plate')),('supplied-background-donor-plate',SBP.REQUEST),(SBP.REQUEST,SBP.CANDIDATE),(SBP.CANDIDATE,SBP.OBS),(SBP.OBS,'background-plates'))
        for u,v in chains:
            downstream=set().union(*(ids(k) for k in (v if isinstance(v,tuple) else (v,))))
            for j in ids(u):
                if not any(any(dep==j for dep,o in selected[i].values()) for i in downstream):issue('UNCONSUMED_SUPPLIED_BACKGROUND_SOURCE',u,'exact independently scoped source stage never reaches its required consumer',j)
    if character_mode=='native-generated':
        for a in s['cast']:
            for lane in ('design','component'):
                for x,y in (('provider-request','authorization'),('executor','started'),('started','terminal'),('terminal-content','settlement'),('terminal','charge'),('billing-record','billing-source'),('billing-source','charge'),('charge','settlement'),('settlement','return-bytes'),('return-bytes','raw'),('raw','batch'),('batch','pack')):
                    u=f'{lane}-{x}@{a}';v=f'{lane}-{y}@{a}'
                    for j in ids(u):
                        if not any(j in anc[i] for i in ids(v)):issue('UNCONSUMED_CHARACTER_EVIDENCE',u,'actual typed character attempt never reaches '+v,j)
            for role,detail in ((f'design-observation@{a}','Actual independent candidate shape, source fidelity and measured owner-approved design not yet proven.'),(f'pose-calibration@{a}','Actual current component landmark calibration and all supported viewpoints require independent proof.'),(f'articulation@{a}','All 45 exact pose jobs need distinct actual assembled pixels, independent visible/amodal observations and exact readiness witness; no numerical fixture or provider record substitutes.')):
                issue('NATIVE_CHARACTER_ACTUAL_PROOF_REQUIRED',role,detail,hold=True)
        # Closed runtime downstream guard verification exists; it cannot make
        # the two actual diagnostic-only worker modes production-ready.
        issue('LAYOUT_SOURCE_CALIBRATION_REQUIRED','layout','Closed adaptive geometry, reviewed constraints and metric-layout workers exist. Actual independently calibrated documentary source geometry, current owner/reviewer and independently approved current articulation remain required; diagnostic CLI cannot substitute.',hold=True)
        issue('ACTUAL_PREVIEW_RENDERER_PROOF_HELD','guides','Distinct numerical guide successor is source-approved metadata only. Native production drawing requires every rate and both physical/held-drawing independently approved preview acceptance. Actual isolated Blender worker and readback proof code is built, but independent real backend isolation enrollment, actual owner MA execution and current observed readback are not yet evidenced; full-length segment-union remains unresolved.',hold=True)
        issue('NATIVE_CHARACTER_TRANSPORT_UNPROVEN','design-work-orders','Actual isolated provider authorization, candidate return bytes, independent observations, signed view/component/pose reviews and current source scope all remain mandatory; static inventory cannot grant them.',hold=True)
    if character_mode=='native-reuse':
        for a in s['cast']:
            # Every exact candidate/observation artifact must be selected,
            # not merely a guard ancestor. No duplicate or abandoned role.
            pairs=(('historical-design-candidate','historical-readoption-jobs'),('historical-component-candidate','historical-readoption-jobs'),('historical-design-candidate','historical-view-observation'),('historical-component-candidate','historical-component-observation'),('historical-view-submission','historical-view-observation'),('historical-component-submission','historical-component-observation'),('historical-view-observation','design-observation'),('historical-component-observation','component-observation'),('historical-design-candidate','design-view'),('historical-component-candidate','component-materialized'),('design-view','c2-package'),('component-materialized','multiview'))
            for x,y in pairs:
                u=f'{x}@{a}';v=f'{y}@{a}'
                for j in ids(u):
                    for artifact in outs[j]:
                        if artifact['kind'] not in dict(req[u].kinds):continue
                        count=sum(artifact['id'] in selected[i] for i in ids(v))
                        if count!=1:issue('HISTORICAL_ROLE_CONSUMPTION',u,'exact historical role '+artifact['id']+' must be selected once by '+v+f'; found {count}',j)
            issue('CROSS_CHAPTER_CHARACTER_IMPORT_UNPROVEN','historical-character-archive@'+a,'Exact old source/owner/catalog and current historical candidate transfer must be live witnessed; no old signature or current pack hash substitution. No actual historical archive transfer proven.',hold=True)
            for role,detail in ((f'design-observation@{a}','Current independent observations and exact current C2 owner approval must be supplied for historical transferred candidate roles.'),(f'pose-calibration@{a}','Historical directional components require actual current calibration and independent C3 measurement.'),(f'articulation@{a}','Current re-adopted geometry needs all 45 exact independently verified pose assemblies and visible/amodal evidence; old approval cannot transfer.')):
                issue('NATIVE_CHARACTER_ACTUAL_PROOF_REQUIRED',role,detail,hold=True)
        issue('LAYOUT_SOURCE_CALIBRATION_REQUIRED','layout','Closed adaptive geometry source-review/constraint/layout workers require current independently verified source calibration; historical geometry and cached approvals cannot substitute.',hold=True)
        issue('ACTUAL_PREVIEW_RENDERER_PROOF_HELD','guides','Re-adopted current assets must pass exact current native preview rendering/readback and independent acceptance at every selected rate.',hold=True)
    if ids('cel-transparent') and not ids('transparent-raster'):issue('MISSING_TRANSPARENT_RASTER','transparent-raster','declared transparent native cel requires actual raster provenance')
    if ids('transparent-raster') and not ids('cel-transparent'):issue('MISSING_TRANSPARENT_CEL','cel-transparent','transparent raster lacks exact transparent cel role')
    # Known architectural seams must not vanish when someone wires only a
    # machine route. Until the typed contracts actually support a predecessor
    # association, they remain explicit independent integration requirements.
    # This is a structural examination, not a live Manifest or runtime
    # witness. A callable/live-authority route (even future enrollment) cannot
    # establish a real isolated process, immutable settlement or delivered art.
    from finish import art_execution as AE
    enrolled=len(AE.EXECUTOR_ENROLLED)
    if blank is None or character_mode=='native-generated':issue('LIVE_EXECUTOR_UNPROVEN','art-authorization',f'{enrolled} enrolled executor registry entries; structural contract cannot prove actual isolated launch/terminal/charge/settlement, current signed provider evidence or live source authority.',hold=True)
    issue('NATIVE_RASTER_MATERIALIZATION_UNPROVEN','native-raster-plan','Fixed individual raster/ledger coordinator exists, but no actual authorized output readback/source-pixel/RPV/visual execution; all missing shadow/set/FX roles remain blocked.',hold=True)
    if render_mode!='optical':issue('INDEPENDENT_LOCAL_RUNTIME_UNPROVEN','renderer-runtime-observation','Actual pinned independently observed local runtime verifier not enrolled; signed checked booleans are not a measured isolation witness.',hold=True)
    issue('ISOLATED_RENDER_EXECUTION_UNPROVEN','optical-execution' if render_mode=='optical' else 'ordinary-prop-render-candidate' if render_mode=='ordinary-prop' else 'render-candidate','Fixed candidate coordinator/Seatbelt backend contract is code only; no actual independently verified host isolation, current signed backend/owner scope, supervised output or semantic visual proof.',hold=True)
    issue('SOUND_EXECUTION_UNPROVEN','sound-worker','Exact sound coordinator and all-output receipt exist; actual authorized nonmusical stems, bounded pinned codecs and independent listening/source acceptance remain unproved.',hold=True)
    issue('FINAL_MUX_EXECUTION_UNPROVEN','ordinary-prop-master-decoded' if render_mode=='ordinary-prop' else 'film','Fixed exact mux intent/master coordinator exists; real installed tool pins, actual authorized source/audio/visual/decoded master and owner playback remain required.',hold=True)
    if render_mode=='ordinary-prop':
        issue('PROP_INTERNAL_MASTER_NO_GENERIC_RELEASE','ordinary-prop-master-decoded','Distinct independently decoded internal mixed-master receipt only; generic film release and owner whole audiovisual release remain deliberately held.',hold=True)
        if s['source_mode']=='typed-text':issue('PROP_ORIGINAL_SOURCE_VIEW_HELD','ordinary-prop-amodal-job','Actual original independently authorized source-view image support not yet connected; no invented panel or omitted source-prop evidence.',hold=True)
    if bound.get('effect-raster'):
        issue('EFFECT_RASTER_TYPED_PROOF','effect-raster','Ordinary finite same-view auxiliary worker and distinct reviewed paint are built; actual independently signed source/geometry and pixels, full per-use proof, and authorized execution remain held. Unsupported crossings, unknown lighting/tethers/weather require optical successor.',hold=True)
    if render_mode=='optical':
        # Calibration branch may be absent before independent pose source
        # acquisition; required actor support/depth cannot then pass. Do
        # not fabricate views or mark the absent branch as complete proof.
        for role in ('optical-camera-intent','optical-calibrated-view-job','optical-calibrated-view-delivery','optical-calibrated-view-intent','optical-calibrated-pose-view','optical-calibrated-reference-intent','optical-actor-reference'):
            if not ids(role):issue('OPTICAL_CALIBRATED_SOURCE_REQUIRED',role,'actual independently calibrated posed source/view/reference acquisition remains required wherever actor metric depth is owed',hold=True)
        issue('OPTICAL_PHYSICAL_LIGHT_HELD','optical-physical-light-proof','No actual independent calibrated incident-light/material instrument or full-frame shadow observer enrolled. Author declaration and body proxies cannot qualify physical lighting.',hold=True)
        issue('OPTICAL_PRODUCTION_LAYERPLAN_HELD','optical-source-proof','Current optical path consumes the exact approved native request and fixed baseline ledger. No independently approved optical-only effect/hidden receiver/metric geometry writer or calibrated observation currently exists; unsupported native layer obligations cannot be stripped or deferred into flattened source input.',hold=True)
        issue('OPTICAL_INDEPENDENT_WITNESS_HELD','optical-review','Real independent source, actual isolated executor, all-frame/sequence/part/empty-plate observers, per-rate video decode and mux permission still unproved. No static role mapping grants authority.',hold=True)
    if (render_mode!='ordinary-prop' and not routes.get('bloodshotlayers',{}).get('raster-provenance')) or (render_mode=='ordinary-prop' and not routes.get('ordinary-prop-ledger',{}).get('prop-layer-ledger')) or (render_mode=='bloodshot' and not routes.get('bloodshot-render-candidate',{}).get('render-raster-provenance')):
        issue('TYPED_RASTER_SOURCE_LINK','actor-raster','Independent RPV source proof routes on layer and candidate both required.',hold=True)
    if any('inputs' in st for st in by.values()):
        issue('INPUT_SELECTION_RUNNER_PROOF','project','actual closed runner selected/guard declaration replayed; this static report cannot prove real publication/current witnesses or runtime guard non-bypass',hold=True)
    # An inventory may describe a graph with held workers/approval/testing,
    # provided every mandatory role is represented structurally. Preflight
    # independently checks every required stage; no partial graph gets a pin.
    contract=None
    if not faults:
        contract=dict(format=CONTRACT,project=p['name'],project_sha256=sha(project_raw),
                      required_stages=[dict(id=i,department=by[i]['department'],outputs={o['id']:o['kind'] for o in outs[i]},needs=by[i].get('needs',[])) for i in by])
    return dict(format=REPORT,version=RULES,authority='STRUCTURAL_REQUIRED_INVENTORY_ONLY_NOT_GATE_PASS_OR_RELEASE',scope_sha256=scope_sha,project_sha256=sha(project_raw),
                character_mode=character_mode,render_mode=render_mode,environment_mode=environment_mode,canonical_pose_slots=list(NC.pose_slots()) if character_mode in ('native-generated','native-reuse') else [],canonical_roles=[dict(id=v.id,department=v.department,kinds=dict(v.kinds),direct=list(v.direct),ancestors=list(v.ancestors),any_direct=list(v.any_direct),mode=v.mode,rate=v.rate,many=v.many,optional=v.optional,any_ancestors=list(v.any_ancestors),guard_direct=list(v.guard_direct),known_worker_entries=list(v.workers)) for v in req.values()],
                bound_rows=rows,current_blank_cel_scope=blank,current_actor_design_scope=actor_report,structural_faults=faults,holds=holds,shape_complete=not faults,executable_scope_complete=not(faults or holds),production_ready=False,status='HELD_COMPLETE_INVENTORY' if contract else 'INCOMPLETE_REQUIRED_SCOPE',contract=contract,contract_sha256=digest(contract) if contract else None,
                static_limitations=['Private preview diagnostic is side branch; never use it as released artwork.','Actor/source role scope is independently pinned; actual source/panel/character/job/audio coverage still checked by registered gates.','No live stage, renderer, observer, keeper, cost or owner approval tested by this structural contract.'],release_requirements=['distinct ordinary-prop internal master/decoded only; generic release unavailable'] if render_mode=='ordinary-prop' else ['current signed source permission','all exact current runner machine gate witnesses','independent actual semantic/visual/audio review','owner playback for exact film version','existing studio/run.py release only'])

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('project',type=Path);p.add_argument('--scope',type=Path,required=True);p.add_argument('--scope-sha256',required=True);p.add_argument('--out',type=Path);p.add_argument('--report',type=Path);p.add_argument('--contract',type=Path)
    a=p.parse_args(argv)
    try:
        # Existing runner/preflight validate actual paths/allowed kinds/commands.
        # No run() or stage invocation.
        sys.path[:0]=[str(ROOT),str(ROOT/'studio'),str(ROOT/'finish')]
        import render  # explicit package rather than legacy grey3d/render.py
        from finish import native_guides as guide_lib
        sys.modules['native_guides']=guide_lib
        import run as RUN,policy as PL,gateset as GS
        project=a.project.resolve();raw=project.read_bytes()
        # A diagnostic draft may be missing future types; RUN.load refusal
        # remains a hold instead of inventing a command/artifact.
        load_problem=None
        try:_,home,_=RUN.load(project,a.out)
        except RUN.Invalid as e:home=project.parent;load_problem=str(e.args[0])
        r=examine(raw,a.scope.read_bytes(),a.scope_sha256,policy=PL.POLICY,routes=GS.ROUTES,root=ROOT,home=home)
        if load_problem:
            r['holds'].append(dict(code='RUNNER_PROJECT_INVALID',role='project',stage=None,detail=load_problem));r['executable_scope_complete']=False
        if a.report:
            with a.report.open('xb') as f:f.write(canon(r))
        if a.contract and r['contract'] is not None:
            with a.contract.open('xb') as f:f.write(canon(r['contract']))
        print(json.dumps(r,indent=2,sort_keys=True));return 0 if r['executable_scope_complete'] else 3
    except (ContractError,ValueError,TypeError,KeyError,OSError) as e:
        print('REFUSED:',e,file=sys.stderr);return 2
if __name__=='__main__':sys.exit(main())
