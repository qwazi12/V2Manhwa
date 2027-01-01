"""Closed static typed-scene scheduler prerequisite checks.

No source bytes, signatures, gates, work claims or execution. Static roles
must be correct before a diagnostic reservation; actual registered AB/N
gates still independently rederive their current source and numeric data.
"""
from pathlib import Path
from collections import Counter

def need(ok,msg):
    if not ok:raise ValueError(msg)

def applies(project):
    kinds={'approved-scene-global-state-admission','typed-story-global-physical-work-roster','typed-scene-local-environment-roster','typed-scene-runtime-physical-calibration-candidate','typed-scene-runtime-acoustic-work','typed-scene-runtime-department-join','typed-scene-runtime-sound-roster','typed-scene-local-environment-input','typed-scene-local-environment-view-work','typed-scene-runtime-physical-work-order','approved-scene-local-audio-intent','typed-scene-runtime-sound-work','typed-story-scene-asset-binding','typed-story-native-candidate','typed-scene-asset-source-authority','typed-scene-design-work-orders','typed-scene-prop-geometry-review','approved-typed-scene-prop-intrinsic-binding','approved-typed-scene-intrinsic-asset-binding','typed-scene-local-metric-work-orders','typed-scene-local-metric-review','approved-typed-scene-local-metric-return','typed-scene-runtime-plan-review','approved-typed-scene-runtime-plan','approved-typed-scene-runtime-stage','typed-scene-runtime-motion-candidate','typed-scene-runtime-camera-world-candidate','typed-scene-global-department-join','typed-scene-local-finishing-work'}
    return any((s.get('run') or [])[-1:] in ([k] for k in kinds) or any(o.get('kind') in kinds for o in s.get('makes',[])) for s in project.get('stages',[]))

def validate(project,home,root,*,outputs=None,selected=None,guards=None):
    if not applies(project):return
    from plan import story_scene_record as SR,story_scene_jobs_record as JR,story_scene_asset_binding as AB,story_scene_native_candidate as N
    from series import scene_asset_source as SAS
    from world import scene_prop_intrinsic as SPI,scene_environment_input as EI,scene_environment_views as EV,scene_environment_roster as ER
    from plan import scene_intrinsic_binding as CB,scene_metric_work as MW
    from motion import scene_local_metric as MR,scene_runtime as RT,scene_runtime_motion as NM,scene_runtime_camera as CW,scene_runtime_physical_work as FP,scene_runtime_physical_intake as FC,scene_global_physical_work as GP
    from finish import scene_runtime_sound as RS,scene_runtime_sound_roster as RSR,scene_runtime_acoustic_work as RAW,scene_local_audio_intent as LAI
    from narration import scene_local_timing as L
    from assets import scene_actor_intrinsic as A
    from motion import worker as W
    from studio import production_contract as PC,run as RUN,policy as PL
    from studio import scene_department_join as DJ
    from studio import scene_global_department_join as GJ
    from finish import scene_finishing_work as FW
    from world import scene_global_state_admission as GS
    from studio import scene_ordinary_plan as OP
    stages={s['id']:s for s in project['stages']}
    if outputs is None:outputs={i:PC.source_outputs(s,home,PL.POLICY,root) for i,s in stages.items()}
    owners={o['id']:(i,o) for i,os_ in outputs.items() for o in os_}
    if selected is None:
        roster={i:[o['id'] for o in os_] for i,os_ in outputs.items()};selected={};guards={}
        for i,s in stages.items():
            available={o['id']:(p,o) for p in s.get('needs',[]) for o in outputs[p]}
            chosen=RUN.selected_inputs(s,roster);selected[i]={j:available[j] for j in chosen};guards[i]={j:v for j,v in available.items() if j not in selected[i]}
    def exact_producer(a,module):
        need(a in owners,'typed scene role not declared in this project')
        sid,out=owners[a];s=stages[sid]
        need(out['kind']==module.KIND and s.get('run')==['{py}',module.WORKER,module.MODE] and s.get('makes')==[module.declaration(a)] and s.get('diagnostic') is True,'typed scene role requires exact trusted diagnostic producer '+a)
        need(not guards[sid] and type(s.get('inputs')) is list,'typed scene selected role cannot be guard-only '+a)
        return sid
    def typed_inputs(sid):return {i:o for i,(_,o) in selected[sid].items()}
    def job_chain(ji):
        sj=exact_producer(ji,JR);roles=typed_inputs(sj)
        need(len(roles)==1 and next(iter(roles.values()))['kind']==SR.KIND,'exact source scene assembly must be selected for scene jobs')
        si=exact_producer(next(iter(roles)),SR);roles=typed_inputs(si)
        need(Counter(o['kind'] for o in roles.values())==Counter({'story-source':1,'story-reading':1}),'exact normalized source and independent reading must be selected')
    def asset_scope(ai):
        sid=exact_producer(ai,AB);roles=typed_inputs(sid)
        need(AB.roles(o['kind'] for o in roles.values()),'exact selected scene jobs, intrinsic prop source and numerical rigs required for asset binding')
        ji=next(i for i,o in roles.items() if o['kind']==JR.KIND);job_chain(ji)
        pi=next(i for i,o in roles.items() if o['kind']=='data');need(roles[pi].get('source') is True,'global intrinsic prop geometry must be directly selected source-root data')
        return ji,{i for i,o in roles.items() if o['kind']=='skeleton'}
    def source_authority_scope(a,mode):
        need(a in owners,'source authority role not declared in this project')
        sid,out=owners[a];s=stages[sid];need(out['kind']==mode and s.get('run')==['{py}',SAS.WORKER,mode] and s.get('makes')==[SAS.declaration(mode,a)] and not s.get('diagnostic'),'source authority requires exact trusted non-draft producer')
        roles=typed_inputs(sid);need(not guards[sid] and SAS.roles(mode,(o['kind'] for o in roles.values())),'exact selected non-draft source authority roles required')
        if mode==SAS.SOURCE:
            raw=next(i for i,o in roles.items() if o['kind']=='data');need(roles[raw].get('source') is True,'exact selected original typed source root required')
            for kind,worker_mode in (('story-source','normalize-source'),('story-reading','normalize-reading')):
                i=next(i for i,o in roles.items() if o['kind']==kind);st=stages[owners[i][0]]
                need(st.get('run')==['{py}','studio/source_normalization.py',worker_mode] and not st.get('diagnostic'),'exact current non-draft source normalization/reader producer required')
                upstream=typed_inputs(owners[i][0]);need(raw in upstream,'source normalization selects foreign raw source')
                if kind=='story-reading':need(any(o['kind']=='story-source' and k in roles for k,o in upstream.items()),'independent reading selects foreign normalized source')
        else:source_authority_scope(next(iter(roles)),SAS.SOURCE)
    def intrinsic_scope(a,mode):
        need(a in owners,'source intrinsic role not declared in this project')
        sid,out=owners[a];s=stages[sid];need(out['kind']==mode and s.get('run')==['{py}',SPI.WORKER,mode] and s.get('makes')==[SPI.declaration(mode,a)] and not s.get('diagnostic'),'source intrinsic role requires exact trusted non-draft producer')
        roles=typed_inputs(sid);need(not guards[sid] and SPI.roles(mode,(o['kind'] for o in roles.values())),'exact selected non-draft intrinsic source roles required')
        if mode==SPI.REVIEW:
            need(all(o.get('source') is True for o in roles.values() if o['kind']=='data'),'intrinsic geometry and calibration must be directly selected independent source roots')
            source_authority_scope(next(i for i,o in roles.items() if o['kind']==SAS.WORK),SAS.WORK)
        else:intrinsic_scope(next(iter(roles)),SPI.REVIEW)
    def env_scope(a):
        sid=exact_producer(a,EI);rr=typed_inputs(sid)
        need(EI.roles(o['kind'] for o in rr.values()),'exact selected local environment plan/stage/metric return required')
        pi=next(j for j,o in rr.items() if o['kind']==RT.PLAN);si=next(j for j,o in rr.items() if o['kind']==RT.STAGE);mi=next(j for j,o in rr.items() if o['kind']==MR.RETURN)
        ss=owners[si][0];need(stages[ss].get('run')==['{py}',RT.WORKER,RT.STAGE] and set(typed_inputs(ss))=={pi,mi} and not guards[ss],'environment source runtime stage selects a foreign plan or metric return')
        # The general RT/MR loops below independently enforce exact
        # non-draft producers and recursive same-source review lineage.
        return pi,si,mi
    currents=set()
    for i,s in stages.items():
        os_=outputs[i];kinds={o['kind'] for o in os_}
        if GS.KIND in kinds or s.get('run')==['{py}',GS.WORKER,GS.MODE]:
            need(len(os_)==1 and os_[0]['kind']==GS.KIND and s.get('run')==['{py}',GS.WORKER,GS.MODE] and s.get('makes')==[GS.declaration(os_[0]['id'])] and not s.get('diagnostic'),'exact approved whole-source local state admission producer required')
            rr=typed_inputs(i);need(not guards[i] and GS.roles(o['kind'] for o in rr.values()),'exact original current metric and all ordinary local state joins required')
            wi=next(j for j,o in rr.items() if o['kind']==MW.KIND);ws=stages[owners[wi][0]]
            need(ws.get('run')==['{py}',MW.WORKER,MW.MODE] and ws.get('makes')==[MW.declaration(wi)] and not ws.get('diagnostic'),'foreign original metric work producer')
            seen=set()
            for j in (j for j,o in rr.items() if o['kind']==GS.J.KIND):
                js=owners[j][0];local=stages[js];lr=typed_inputs(js)
                need(local.get('run')==['{py}',GS.J.WORKER,GS.J.KIND] and local.get('makes') in ([GS.J.declaration(j)],[GS.J.declaration(j,scoped=True)]) and not local.get('diagnostic'),'exact current ordinary local state join required')
                pp=[x for x,o in lr.items() if o['kind']=='plan-2'];need(len(pp)==1 and pp[0] not in seen,'missing or duplicate ordinary source-local plan in whole-source state join');pi=pp[0];seen.add(pi);ps=owners[pi][0]
                need(stages[ps].get('run')==['{py}',OP.WORKER,OP.MODE] and not stages[ps].get('diagnostic'),'foreign legacy or diagnostic local source plan')
                roots=[x for x,o in typed_inputs(ps).items() if o['kind']==RT.PLAN];need(len(roots)==1,'missing exact approved local runtime plan')
                ancestry=set();stack=list(roots)
                while stack:
                    x=stack.pop()
                    if x in ancestry:continue
                    ancestry.add(x);stack.extend(typed_inputs(owners[x][0]))
                need(wi in ancestry,'local ordinary state join belongs to another original metric source scope')
        if GP.KIND in kinds or s.get('run')==['{py}',GP.WORKER,GP.MODE]:
            need(len(os_)==1 and os_[0]['kind']==GP.KIND,'exact single global physical work roster required')
            sid=exact_producer(os_[0]['id'],GP);rr=typed_inputs(sid)
            need(GP.roles(o['kind'] for o in rr.values()),'exact selected global metric and all local physical work roles required')
            wi=next(j for j,o in rr.items() if o['kind']==MW.KIND);qs={j for j,o in rr.items() if o['kind']==FP.KIND};cs={j for j,o in rr.items() if o['kind']==FC.KIND};seen=set()
            for q in qs:
                s0=exact_producer(q,FP);n=next(iter(typed_inputs(s0)));s1=exact_producer(n,NM);r1=typed_inputs(s1)
                p=next(j for j,o in r1.items() if o['kind']==RT.PLAN);pr=next(iter(typed_inputs(owners[p][0])));m=next(iter(typed_inputs(owners[pr][0])));review=next(iter(typed_inputs(owners[m][0])))
                need(wi in typed_inputs(owners[review][0]),'foreign global metric scope of local physical work')
            for c in cs:
                c0=exact_producer(c,FC);cr=typed_inputs(c0);q=next(j for j,o in cr.items() if o['kind']==FP.KIND)
                need(q in qs and q not in seen,'foreign or duplicate optional local physical calibration scope');seen.add(q)
        if FC.KIND in kinds or s.get('run')==['{py}',FC.WORKER,FC.MODE]:
            need(len(os_)==1 and os_[0]['kind']==FC.KIND and s.get('run')==['{py}',FC.WORKER,FC.MODE] and s.get('makes')==[FC.declaration(os_[0]['id'])] and s.get('diagnostic') is True,'exact trusted diagnostic local physical calibration producer required')
            rr=typed_inputs(i);need(not guards[i] and FC.roles(o['kind'] for o in rr.values()),'exact current local physical work plus independent raw calibration required')
            wi=next(j for j,o in rr.items() if o['kind']==FP.KIND);ci=next(j for j,o in rr.items() if o['kind']=='data');exact_producer(wi,FP)
            need(rr[ci].get('source') is True,'exact separately registered raw calibration source root required')
        if FP.KIND in kinds or s.get('run')==['{py}',FP.WORKER,FP.MODE]:
            need(len(os_)==1 and os_[0]['kind']==FP.KIND and s.get('run')==['{py}',FP.WORKER,FP.MODE] and s.get('makes')==[FP.declaration(os_[0]['id'])] and s.get('diagnostic') is True,'exact trusted diagnostic local physical work producer required')
            rr=typed_inputs(i);need(not guards[i] and FP.roles(o['kind'] for o in rr.values()),'exact sole current local native motion candidate required for physical work')
            ni=next(iter(rr));ns=exact_producer(ni,NM);need(NM.roles(o['kind'] for o in typed_inputs(ns).values()),'foreign local native candidate parent scope')
        if ER.KIND in kinds or s.get('run')==['{py}',ER.WORKER,ER.MODE]:
            need(len(os_)==1 and os_[0]['kind']==ER.KIND,'exact single whole-source environment roster required')
            sid=exact_producer(os_[0]['id'],ER);rr=typed_inputs(sid)
            need(ER.roles(o['kind'] for o in rr.values()),'exact selected whole-source metric and local environment/view roster required')
            wi=next(j for j,o in rr.items() if o['kind']==MW.KIND);ee={j for j,o in rr.items() if o['kind']==EI.KIND};vv={j for j,o in rr.items() if o['kind']==EV.KIND};used=set()
            for ei in ee:
                _,_,mi=env_scope(ei);mr=next(iter(typed_inputs(owners[mi][0])));need(wi in typed_inputs(owners[mr][0]),'foreign local environment metric work in global roster')
            for ci in vv:
                cs=exact_producer(ci,EV);cr=typed_inputs(cs);need(EV.roles(o['kind'] for o in cr.values()),'foreign local view-work role')
                ei=next(j for j,o in cr.items() if o['kind']==EI.KIND);need(ei in ee and ei not in used,'foreign or duplicate direct local environment/view roster pairing');used.add(ei)
            need(used==ee,'incomplete direct environment/view roster pairing')
        if EI.KIND in kinds or s.get('run')==['{py}',EI.WORKER,EI.MODE]:
            need(len(os_)==1 and os_[0]['kind']==EI.KIND,'exact single local environment input required')
            env_scope(os_[0]['id'])
        if EV.KIND in kinds or s.get('run')==['{py}',EV.WORKER,EV.MODE]:
            need(len(os_)==1 and os_[0]['kind']==EV.KIND,'exact single local environment view-work required')
            sid=exact_producer(os_[0]['id'],EV);rr=typed_inputs(sid)
            need(EV.roles(o['kind'] for o in rr.values()),'exact selected local environment and camera-world diagnostic roles required')
            ei=next(j for j,o in rr.items() if o['kind']==EI.KIND);ci=next(j for j,o in rr.items() if o['kind']==CW.KIND)
            pi,si,mi=env_scope(ei);cs=exact_producer(ci,CW);cr=typed_inputs(cs)
            need(CW.roles(o['kind'] for o in cr.values()) and {j for j,o in cr.items() if o['kind'] in (RT.PLAN,RT.STAGE)}=={pi,si},'foreign local camera plan/stage in environment view-work')
            # The global camera/native loops enforce its exact native and rig
            # roster; here identity equality ensures it is the ENV world.
        if CW.KIND in kinds or s.get('run')==['{py}',CW.WORKER,CW.MODE]:
            need(len(os_)==1 and os_[0]['kind']==CW.KIND and s.get('run')==['{py}',CW.WORKER,CW.MODE] and s.get('makes')==[CW.declaration(os_[0]['id'])] and s.get('diagnostic') is True,'exact trusted diagnostic local camera/world producer required')
            rr=typed_inputs(i);need(not guards[i] and CW.roles(o['kind'] for o in rr.values()),'exact selected local native camera/world roles required')
            ni=next(j for j,o in rr.items() if o['kind']==NM.KIND);ns=owners[ni][0];nr=typed_inputs(ns)
            need(stages[ns].get('run')==['{py}',NM.WORKER,NM.MODE] and NM.roles(o['kind'] for o in nr.values()) and set(rr)-{ni}=={j for j,o in nr.items() if o['kind']!='data'},'foreign local motion/rig/articulation prior scope')
        if RAW.KIND in kinds or s.get('run')==['{py}',RAW.WORKER,RAW.MODE]:
            need(len(os_)==1 and os_[0]['kind']==RAW.KIND and s.get('run')==['{py}',RAW.WORKER,RAW.MODE] and s.get('makes')==[RAW.declaration(os_[0]['id'])] and s.get('diagnostic') is True,'exact trusted source acoustic work producer required')
            rr=typed_inputs(i);need(not guards[i] and RAW.roles(o['kind'] for o in rr.values()),'exact current global source sound roster required')
            exact_producer(next(iter(rr)),RSR)
        if RSR.KIND in kinds or s.get('run')==['{py}',RSR.WORKER,RSR.MODE]:
            need(len(os_)==1 and os_[0]['kind']==RSR.KIND and s.get('run')==['{py}',RSR.WORKER,RSR.MODE] and s.get('makes')==[RSR.declaration(os_[0]['id'])] and s.get('diagnostic') is True,'exact trusted diagnostic global runtime sound roster required')
            rr=typed_inputs(i);need(not guards[i] and RSR.roles(o['kind'] for o in rr.values()),'exact ordered current source scene sound roles required')
            for k in rr:exact_producer(k,RS)
        if LAI.KIND in kinds or s.get('run')==['{py}',LAI.WORKER,LAI.MODE]:
            need(len(os_)==1 and os_[0]['kind']==LAI.KIND and s.get('run')==['{py}',LAI.WORKER,LAI.MODE] and s.get('makes')==[LAI.declaration(os_[0]['id'])] and not s.get('diagnostic'),'exact approved-source local audio intent producer required')
            rr=typed_inputs(i);need(not guards[i] and LAI.roles(o['kind'] for o in rr.values()),'exact selected approved local plan and original audio intent')
            pi=next(j for j,o in rr.items() if o['kind']==RT.PLAN);ai=next(j for j,o in rr.items() if o['kind']=='audio-intent');need(stages[owners[pi][0]].get('run')==['{py}',RT.WORKER,RT.PLAN] and rr[ai].get('source') is True,'foreign source-local plan or global audio intent producer')
        if RS.KIND in kinds or s.get('run')==['{py}',RS.WORKER,RS.MODE]:
            need(len(os_)==1 and os_[0]['kind']==RS.KIND and s.get('run')==['{py}',RS.WORKER,RS.MODE] and s.get('makes')==[RS.declaration(os_[0]['id'])] and s.get('diagnostic') is True,'exact trusted diagnostic source runtime sound producer required')
            rr=typed_inputs(i);need(not guards[i] and RS.roles(o['kind'] for o in rr.values()),'exact selected local plan/stage/global audio intent and optional reviewed original timing required')
            pi=next(j for j,o in rr.items() if o['kind']==RT.PLAN);si=next(j for j,o in rr.items() if o['kind']==RT.STAGE);ss=owners[si][0]
            need(stages[ss].get('run')==['{py}',RT.WORKER,RT.STAGE] and pi in typed_inputs(ss),'foreign runtime plan in sound work')
            ai=next(j for j,o in rr.items() if o['kind']=='audio-intent');need(rr[ai].get('source') is True,'global audio intent must be original source root')
            li=[j for j,o in rr.items() if o['kind']==L.KIND]
            if li:exact_producer(li[0],L)
        if NM.KIND in kinds or s.get('run')==['{py}',NM.WORKER,NM.MODE]:
            need(len(os_)==1 and os_[0]['kind']==NM.KIND and s.get('run')==['{py}',NM.WORKER,NM.MODE] and s.get('makes')==[NM.declaration(os_[0]['id'])] and s.get('diagnostic') is True,'exact trusted diagnostic runtime motion producer required')
            rr=typed_inputs(i);need(not guards[i] and NM.roles(o['kind'] for o in rr.values()),'exact selected local runtime plan/stage rig/articulation and segment model required')
            pi=next(j for j,o in rr.items() if o['kind']==RT.PLAN);si=next(j for j,o in rr.items() if o['kind']==RT.STAGE);ss=owners[si][0]
            need(stages[ss].get('run')==['{py}',RT.WORKER,RT.STAGE] and pi in typed_inputs(ss),'foreign runtime plan in motion candidate')
            mod=next(o for o in rr.values() if o['kind']=='data');need(mod.get('source') is True and Path(mod['path']).resolve()==W.MODEL.resolve(),'exact selected shipped segment model required')
        for mode in RT.MODES:
            if mode in kinds or s.get('run')==['{py}',RT.WORKER,mode]:
                need(len(os_)==1 and os_[0]['kind']==mode and s.get('run')==['{py}',RT.WORKER,mode] and s.get('makes')==[RT.declaration(mode,os_[0]['id'])] and not s.get('diagnostic'),'exact trusted non-draft local runtime plan/stage producer required')
                rr=typed_inputs(i);need(not guards[i] and RT.roles(mode,(o['kind'] for o in rr.values())),'exact selected local runtime scope required')
                if mode==RT.REVIEW:
                    mi=next(iter(rr));ms=owners[mi][0];need(stages[ms].get('run')==['{py}',MR.WORKER,MR.RETURN],'exact current local metric return producer required')
                elif mode==RT.PLAN:
                    ri=next(iter(rr));rs=owners[ri][0];need(stages[rs].get('run')==['{py}',RT.WORKER,RT.REVIEW],'exact trusted local runtime plan review required')
                else:
                    pi=next(j for j,o in rr.items() if o['kind']==RT.PLAN);mi=next(j for j,o in rr.items() if o['kind']==MR.RETURN);ps=owners[pi][0]
                    need(stages[ps].get('run')==['{py}',RT.WORKER,RT.PLAN],'exact trusted runtime plan producer required')
                    ri=next(iter(typed_inputs(ps)));rs=owners[ri][0]
                    need(stages[rs].get('run')==['{py}',RT.WORKER,RT.REVIEW] and set(typed_inputs(rs))=={mi},'foreign local metric return in runtime stage')
        if FW.KIND in kinds or s.get('run')==['{py}',FW.WORKER,FW.MODE]:
            need(len(os_)==1 and os_[0]['kind']==FW.KIND and s.get('run')==['{py}',FW.WORKER,FW.MODE] and s.get('makes')==[FW.declaration(os_[0]['id'])] and s.get('diagnostic') is True,'exact trusted diagnostic local finishing work required')
            rr=typed_inputs(i);need(not guards[i] and FW.roles(o['kind'] for o in rr.values()),'exact selected current global and local department work required')
            gi=next(j for j,o in rr.items() if o['kind']==GJ.KIND);ji=next(j for j,o in rr.items() if o['kind']==DJ.KIND);gs=owners[gi][0]
            need(stages[gs].get('run')==['{py}',GJ.WORKER,GJ.MODE] and ji in typed_inputs(gs),'local scene work is foreign to selected whole-source aggregate')
        if GJ.KIND in kinds or s.get('run')==['{py}',GJ.WORKER,GJ.MODE]:
            need(len(os_)==1 and os_[0]['kind']==GJ.KIND and s.get('run')==['{py}',GJ.WORKER,GJ.MODE] and s.get('makes')==[GJ.declaration(os_[0]['id'])] and s.get('diagnostic') is True,'exact trusted diagnostic whole-source department join')
            rr=typed_inputs(i);need(not guards[i] and GJ.roles(o['kind'] for o in rr.values()),'complete exact local joins and global department roster roles required')
            wi=next(j for j,o in rr.items() if o['kind']==MW.KIND)
            joins=[j for j,o in rr.items() if o['kind']==DJ.KIND];local={}
            for j in joins:
                js=owners[j][0];rj=typed_inputs(js);need(stages[js].get('run')==['{py}',DJ.WORKER,DJ.MODE] and DJ.roles(o['kind'] for o in rj.values()),'exact trusted local department work required')
                for k in ('sound','actor_view','environment_views','physical'):
                    local.setdefault(k,set()).add(next(x for x,o in rj.items() if o['kind']==DJ.ROLES[k]))
            for global_kind,worker,mode,keys in ((GJ.SR.KIND,GJ.SR.WORKER,GJ.SR.MODE,{'sound'}),(GJ.ACTOR,'assets/scene_actor_global_work.py',GJ.ACTOR,{'actor_view'}),(GJ.ENV,'world/scene_environment_roster.py',GJ.ENV,{'environment_views'}),(GJ.GP.KIND,GJ.GP.WORKER,GJ.GP.MODE,{'physical'})):
                gi=next(j for j,o in rr.items() if o['kind']==global_kind);gs=owners[gi][0];gr=typed_inputs(gs)
                need(stages[gs].get('run')==['{py}',worker,mode],'exact trusted whole-source department roster producer')
                for k in keys:need({j for j,o in gr.items() if o['kind']==DJ.ROLES[k]}==local[k] and len(local[k])==len(joins),'global roster omitted or substituted local department scene')
                if global_kind!=GJ.SR.KIND:need(wi in gr,'foreign global metric source work')
            ai=next(j for j,o in rr.items() if o['kind']==GJ.AC.KIND);ats=owners[ai][0];sr=next(j for j,o in rr.items() if o['kind']==GJ.SR.KIND)
            need(stages[ats].get('run')==['{py}',GJ.AC.WORKER,GJ.AC.MODE] and set(typed_inputs(ats))=={sr},'foreign acoustic source roster')
        if DJ.KIND in kinds or s.get('run')==['{py}',DJ.WORKER,DJ.MODE]:
            need(len(os_)==1 and os_[0]['kind']==DJ.KIND and s.get('run')==['{py}',DJ.WORKER,DJ.MODE] and s.get('makes')==[DJ.declaration(os_[0]['id'])] and s.get('diagnostic') is True,'exact trusted diagnostic local department join required')
            rr=typed_inputs(i);need(not guards[i] and DJ.roles(o['kind'] for o in rr.values()),'exact selected all local department roles required')
            r={k:next(j for j,o in rr.items() if o['kind']==v) for k,v in DJ.ROLES.items()}
            for k,(mod,_,__) in DJ.DRAFTS.items():
                sid=owners[r[k]][0];st=stages[sid]
                need(st.get('run')==['{py}',mod.WORKER,mod.MODE] and st.get('makes')==[mod.declaration(r[k])] and st.get('diagnostic') is True,'exact local diagnostic department predecessor '+k)
                src=set(typed_inputs(sid))
                wanted={'motion':{'plan','stage'},'camera_world':{'plan','stage','motion'},'actor_drawing':{'plan','stage','motion'},'environment_views':{'camera_world'},'sound':{'plan','stage'},'physical':{'motion'},'actor_view':{'actor_drawing','camera_world'}}[k]
                need({r[q] for q in wanted}<=src,'foreign declared local runtime predecessor '+k)
        for mode in MR.MODES:
            if mode in kinds or s.get('run')==['{py}',MR.WORKER,mode]:
                need(len(os_)==1 and os_[0]['kind']==mode and s.get('run')==['{py}',MR.WORKER,mode] and s.get('makes')==[MR.declaration(mode,os_[0]['id'])] and not s.get('diagnostic'),'exact local metric return/review producer required')
                rr=typed_inputs(i);need(not guards[i] and MR.roles(mode,(o['kind'] for o in rr.values())),'exact selected local metric review/return scope required')
                if mode==MR.REVIEW:
                    wi=next(j for j,o in rr.items() if o['kind']==MW.KIND);ws=owners[wi][0]
                    need(stages[ws].get('run')==['{py}',MW.WORKER,MW.MODE] and all(o.get('source') is True for o in rr.values() if o['kind']=='data'),'exact trusted metric work and independent documentary source roots required')
                else:
                    ri=next(iter(rr));rs=owners[ri][0];need(stages[rs].get('run')==['{py}',MR.WORKER,MR.REVIEW],'exact trusted local metric review producer required')
        if MW.KIND in kinds or s.get('run')==['{py}',MW.WORKER,MW.MODE]:
            need(len(os_)==1 and os_[0]['kind']==MW.KIND and s.get('run')==['{py}',MW.WORKER,MW.MODE] and s.get('makes')==[MW.declaration(os_[0]['id'])] and not s.get('diagnostic'),'exact local metric source work producer required')
            rs=typed_inputs(i);need(not guards[i] and MW.roles(o['kind'] for o in rs.values()),'exact selected same-source normalized source/reader and approved combined intrinsic binding required')
            bi=next(j for j,o in rs.items() if o['kind']==CB.KIND);bs=owners[bi][0];b=typed_inputs(bs)
            need(stages[bs].get('run')==['{py}',CB.WORKER,CB.MODE] and CB.roles(o['kind'] for o in b.values()),'exact combined intrinsic producer required')
            wi=next(j for j,o in b.items() if o['kind']==SAS.WORK);source_authority_scope(wi,SAS.WORK)
            so=next(iter(typed_inputs(owners[wi][0])));sr=typed_inputs(owners[so][0])
            need({j for j,o in rs.items() if o['kind'] in ('story-source','story-reading')}=={j for j,o in sr.items() if o['kind'] in ('story-source','story-reading')},'foreign source/reading in scene-local metric work')
        if CB.KIND in kinds or s.get('run')==['{py}',CB.WORKER,CB.MODE]:
            need(len(os_)==1 and os_[0]['kind']==CB.KIND and s.get('run')==['{py}',CB.WORKER,CB.MODE] and s.get('makes')==[CB.declaration(os_[0]['id'])] and not s.get('diagnostic'),'exact combined intrinsic source producer required')
            roles=typed_inputs(i);need(not guards[i] and CB.roles(o['kind'] for o in roles.values()),'exact selected source work and actual intrinsic actor/prop roles required')
            wi=next(k for k,o in roles.items() if o['kind']==SAS.WORK);source_authority_scope(wi,SAS.WORK)
            ai=next(k for k,o in roles.items() if o['kind']==A.KIND);asid=owners[ai][0];ast=stages[asid];ar=typed_inputs(asid)
            need(ast.get('run')==['{py}',A.WORKER,A.MODE] and ast.get('makes')==[A.declaration(ai)] and not ast.get('diagnostic') and not guards[asid] and A.roles(o['kind'] for o in ar.values()) and wi in ar,'combined intrinsic actor scope not the exact current source work producer')
            pi=next((k for k,o in roles.items() if o['kind']==SPI.BIND),None)
            if pi:
                intrinsic_scope(pi,SPI.BIND);rv=next(iter(typed_inputs(owners[pi][0])));need(wi in typed_inputs(owners[rv][0]),'combined intrinsic prop review selects foreign source work')
        for mode in SPI.MODES:
            if mode in kinds or s.get('run')==['{py}',SPI.WORKER,mode]:
                need(len(os_)==1 and os_[0]['kind']==mode,'exact single intrinsic prop review/binding output required')
                intrinsic_scope(os_[0]['id'],mode)
        for mode in SAS.MODES:
            if mode in kinds or s.get('run')==['{py}',SAS.WORKER,mode]:
                need(len(os_)==1 and os_[0]['kind']==mode,'exact single source authorization/design work output required')
                source_authority_scope(os_[0]['id'],mode)
        if AB.KIND in kinds or s.get('run')==['{py}',AB.WORKER,AB.MODE]:
            need(len(os_)==1 and os_[0]['kind']==AB.KIND,'exact standalone typed source asset binding output required')
            asset_scope(os_[0]['id'])
        if N.KIND in kinds or s.get('run')==['{py}',N.WORKER,N.MODE]:
            need(len(os_)==1 and os_[0]['kind']==N.KIND,'exact standalone typed source native scene candidate required')
            sid=exact_producer(os_[0]['id'],N);roles=typed_inputs(sid)
            need(N.roles(o['kind'] for o in roles.values()),'exact selected native scene jobs, shared typed asset binding, local metric data, segment model and rig roles required')
            ji=next(j for j,o in roles.items() if o['kind']==JR.KIND);ai=next(j for j,o in roles.items() if o['kind']==AB.KIND)
            want,rigs=asset_scope(ai);need(ji==want,'native scene and global asset binding select different source jobs')
            local={j for j,o in roles.items() if o['kind']=='skeleton'};need(local<=rigs,'native scene selected a foreign rig outside shared intrinsic asset binding')
            datas=[o for o in roles.values() if o['kind']=='data'];need(all(o.get('source') is True for o in datas) and sum(Path(o['path']).resolve()==W.MODEL.resolve() for o in datas)==1,'exact directly selected shipped segment model and local source packet required')
            currents.add((ji,ai))
    need(len(currents)<=1,'all native scenes must select the same source jobs and one shared typed global asset binding')
