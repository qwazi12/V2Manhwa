"""Static canonical chapter continuation through ordinary source, metric,
runtime and ordinary scene and chapter pictures, without opening media or executing.

Only caller-supplied exact current registered metadata envelopes and source
pins (not authority) are consumed. Every proposed stage is materialized by
the actual closed DG validator. Missing source/calibration/approval inputs
are explicit; no arbitrary script or camera choreography is generated here.
"""
import argparse,copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:sys.path.insert(0,str(ROOT))
if str(ROOT/'studio') not in sys.path:sys.path.insert(0,str(ROOT/'studio'))
from studio import department_graph as DG,production_contract as PC,policy as PL,run as RUN
from studio import scene_pipeline_requests as SP,chapter_sound_requests as sound
from series import chapter_scene_asset_source as C
from assets import chapter_scene_actor_intrinsic as A,chapter_scene_ordinary_actor_binding as CAB,chapter_scene_design_dispatch as DD
from world import chapter_scene_prop_intrinsic as P,chapter_environment_intrinsic as E
from plan import chapter_scene_intrinsic_metric_work as M,schema as X
from narration import chapter_scene_narration_record as N,chapter_scene_timing as NT
from motion import chapter_scene_local_metric as LM,chapter_scene_runtime as RT,scene_ordinary_motion as SOM,worker as W,source_performance as PERF
from world import source_reaction_scope as REACT
from studio import chapter_scene_ordinary as CRO,chapter_global_source_scope as CG
from world import chapter_global_state_admission as GST
from finish import chapter_global_audio_work as GAW,chapter_local_audio_intent as LAI
FORMAT='chapter-pipeline-continuation-1'
FIELDS={'scene_records','department_profile','source_work','audio_intent','narration_metadata','narration_audio','approved_narration','actor_binding','prop_binding','environment_binding','environment_documents','metric_work','metric_returns','metric_documents','segment_model','design_selection','world_evidence','environment_evidence','visual_evidence'}
need=SP.need

def _reuse_lookup(project,home,root,selected,guards):
    """Index actual runner selections, then reconstruct each unique match."""
    def identity(worker,output,ids,deps,guard_ids):
        # All three visual clips share the same candidate, motion and shots.
        rate=output.get('fps')
        need(rate is None or type(rate) is int,'invalid chapter output fps')
        return worker,output['kind'],rate,tuple(ids),frozenset(deps),frozenset(guard_ids)
    existing_jobs={}
    for ix,st in enumerate(project['stages']):
        if 'run' not in st or len(st['makes'])!=1:continue
        # Native exposure consumes all direct dependencies implicitly.
        sid=st['id']
        key=identity(st['run'][1],st['makes'][0],selected[sid],st.get('needs',()),guards[sid])
        existing_jobs.setdefault(key,[]).append((ix,st))
    def lookup(q,worker,output,guard_ids):
        key=identity(worker,output,q['inputs'],q['needs'],guard_ids)
        hits=existing_jobs.get(key,[])
        need(len(hits)<=1,'ambiguous repeated chapter continuation source job')
        if not hits:return None
        ix,st=hits[0]
        source_q=dict(q,id=st['id'],needs=st['needs'],params=dict(q['params'],output_id=st['makes'][0]['id']))
        prefix=dict(project,stages=project['stages'][:ix])
        expected=DG.extend(prefix,[source_q],home,root=root)['project']['stages'][-1]
        need(st==expected,'existing chapter stage differs; no overwrite')
        return st
    return lookup

def continuation(project,home,inputs,current_pins,*,root=ROOT):
    need(type(inputs) is dict and set(inputs)<=FIELDS,'unknown chapter continuation input field')
    need(type(current_pins) is dict and all(k==SP.pin_shape(v)['id'] for k,v in current_pins.items()),'exact supplied current registered pin roster required')
    home,root=Path(home).resolve(),Path(root).resolve()
    by,out,edges,anc,selected,guards=PC.project_structure(project,PL.POLICY,root,home)
    owners={o['id']:(sid,o) for sid,rows in out.items() for o in rows}
    reuse=_reuse_lookup(project,home,root,selected,guards)
    from studio import chapter_department_orders as DO
    department_orders={}
    profile=production=None
    requests=[];holds=[];bindings=[];global_roles={};design_roster=[];narrator=None;wi=None
    def hold(scope,message):holds.append(dict(scope=scope,reason=str(message)))
    def role(p,k=None,source=False):
        SP.pin_shape(p,k);i=SP.exact_pin(current_pins,p)
        if i not in owners:raise SP.Missing('exact artifact lacks project declaration '+i)
        sid,o=owners[i]
        need(sid in by,'pending chapter request cannot supply evidence '+i)
        st=by[sid]
        need(o['kind']==p['kind'] and not st.get('diagnostic') and (not source or o.get('source') is True),'wrong exact current non-draft role '+i)
        if source:need(o.get('hash')==p['sha256'],'source root has no exact declared current hash '+i)
        return i
    def producer(i,mode):
        s,_=owners[i];need(RUN.coordinator_mode(by[s])==mode,'foreign exact current trusted producer '+i)
    def doc(key,k,mode=None):
        p,d=SP.document(inputs.get(key),k,current_pins);i=role(p,k)
        if mode:producer(i,mode)
        return p,d,i
    def add(scope,suffix,mode,ids,guard_ids=(),params=None):
        need(wi is not None,'canonical source work anchor missing')
        key=W.sha(W.canon([project['name'],wi]))[:12];sid='cp-'+key+'-'+scope+'-'+suffix
        allids=[*ids,*guard_ids];need(len(allids)==len(set(allids)),'duplicate selected/guard source role')
        deps=list(dict.fromkeys(owners[i][0] for i in allids))
        available={o['id'] for n in deps for o in out[n]}
        need(set(allids)==available,'current dependency exposes undeclared sibling/guard')
        if mode=='sound-stems':
            return sound.register_stems(sid,ids,guard_ids,params,deps,project,home,root,
                                        requests,owners,out,selected,guards)
        params=dict(params or {},output_id=sid);worker,dept,makes=DG.declaration(mode,sid,params)
        need(len(makes)==1 and makes[0]['id']==sid,'unexpected chapter coordinator output')
        q=dict(id=sid,mode=mode,needs=deps,inputs=list(ids),params=params)
        # Reuse a uniquely exact existing declaration even if it has an
        # older operator-chosen artifact ID. Never repeat the same source
        # job or accept another same-kind output on unrelated inputs.
        st=reuse(q,worker,makes[0],guard_ids)
        if st is not None:
            existing=st['makes'][0]['id'];eid=st['id']
            need((sid not in by or sid==eid) and (sid not in owners or sid==existing),
                 'chapter continuation ID collision; no overwrite')
            return existing
        need(sid not in by and sid not in owners,'chapter continuation ID collision; no overwrite')
        requests.append(q);out[sid]=makes;owners[sid]=(sid,makes[0])
        return sid
    def result():
        p=DG.extend(project,requests,home,root=root)['project'] if requests else copy.deepcopy(project)
        return dict(format=FORMAT,status='STATIC_GRAPH_PROPOSAL_ONLY',source_work=wi,requests=requests,scenes=bindings,global_roles=global_roles,design_work=design_roster,production_profile=production,department_orders=department_orders,holds=holds,project=p,actual_source_grant_verified=False,can_execute=False,production_release=False)
    try:
        wp,work,wi=doc('source_work',C.WORK,C.WORK)
        need(work['format']==C.WORK_RULE and work['production_release'] is False and work['provider_authorized'] is False and work['source_event'],'foreign canonical chapter source work')
        for k in ('source_authority','source','normalized','reading','chapter_record','research'):role(work[k])
        scenes=work['scene_scope']['scenes'];need(scenes and len({x['scene'] for x in scenes})==len(scenes),'missing exact canonical source scene roster')
        # One canonical chapter design request groups all actor work. Real
        # candidate dispatch is still bound to an independently signed exact
        # selected job subset; no provider execution or duplicate acquisition.
        roster=DD.roster(work);byjob={j['job_id']:j for j in work['jobs']}
        for j in roster:
            if j['subject']['kind']!='character':continue
            req=byjob[j['job']]['requirements']
            rs=[f'turnaround:{x}' for x in req['views']]+[f'expression:{x}' for x in req['expressions']]+[f"hand:{x['side']}:{x['face']}" for x in req['hand_views']]+[f"foot:{x['side']}:{x['view']}" for x in req['foot_views']]
            need(len(rs)==len(set(rs)),'duplicate canonical design component requirement')
            design_roster.append(dict(canonical_job=j['job'],subject=j['subject'],state=j['state'],required_roles=rs,source_panels=j['panels'],holds=j['holds'],candidate_request_count=len(rs),provider_authorized=False))
        if 'department_profile' in inputs:
            pp,profile,pi=doc('department_profile','data')
            role(pp,'data',source=True)
            need(owners[pi][0]=='src-department-profile','department profile must be the original factory source')
            intent=doc('audio_intent','audio-intent')[1] if inputs.get('audio_intent') else None
            production=DO.chapter_profile(profile,work['scene_scope'],project,intent)
        else:
            hold('department-setup','missing exact chapter department profile')
        new_design=production is None or production['character_mode']=='native-generated'
        need(new_design or inputs.get('design_selection') is None,'new design selection conflicts with existing character source')
        if new_design and (not inputs.get('actor_binding') or inputs.get('design_selection') is not None):
            from studio import provider_tool_inputs as PTI
            scoped=PTI.chapter_tools(by,owners,current_pins,home)
            tools=[]
            for k in DD.TOOL:
                found=([scoped['design-tool-'+k]] if scoped is not None else
                       [v for v in current_pins.values() if v['kind']==k])
                if len(found)==1:tools.append(role(found[0],k,source=True))
                else:hold('design-tools','missing or ambiguous exact given '+k)
            if len(tools)==len(DD.TOOL):
                req=add('global','design-request',DD.REQUEST,[wi,*tools]);global_roles['design_request']=req
                choice=inputs.get('design_selection')
                if choice is None:hold('design','owner and distinct independent reviewer must select exact canonical character jobs/current appearance; no provider work')
                else:
                    eligible={x['canonical_job'] for x in design_roster if not x['holds']}
                    need(type(choice) is list and choice and len(set(choice))==len(choice) and set(choice)<=eligible,'foreign, duplicate or unresolved canonical design selection')
                    wanted={p['crop_sha256'] for j in choice for p in byjob[j]['source_panels']}
                    refs=[];chapter_owner=owners[work['chapter_record']['id']][0];allowed=anc[chapter_owner]
                    for h in sorted(wanted):
                        hits=[v for v in current_pins.values() if v['kind'] in ('data','panel') and v['sha256']==h and v['id'] in owners and owners[v['id']][0] in allowed and owners[v['id']][1].get('source')]
                        if len(hits)!=1:hold('design-crop','missing/ambiguous exact current chapter source crop '+h);continue
                        refs.append(role(hits[0],source=True))
                    if len(refs)==len(wanted) and refs:
                        global_roles['grouped_design_jobs']=add('global','design-jobs',DD.JOBS,[req,*refs])
                        hold('design-dispatch','actual owner and independent panel-state review still required before grouped candidate work order; provider authorization separate')
            elif inputs.get('design_selection') is not None:hold('design','cannot request grouped character-design jobs until all exact provider tool declarations exist')

        ip,intent,ai=doc('audio_intent','audio-intent');role(ip,'audio-intent',source=True)
        need(intent['format']=='audio-intent-1' and intent['narration'] in ('spoken','wordless') and intent.get('effects') is True and isinstance(intent.get('reason'),str) and intent['reason'].strip(),'exact given chapter audio intent required')
        spoken=intent['narration']=='spoken'
        if spoken:
            mi=role(inputs.get('narration_metadata') or {},N.R.SOURCE,source=True) if inputs.get('narration_metadata') else None
            ni=role(inputs.get('narration_audio') or {},N.AUDIO,source=True) if inputs.get('narration_audio') else None
            if inputs.get('approved_narration'):
                np,narrator,nid=doc('approved_narration',N.NARRATOR,N.NARRATOR)
                need(narrator['work']==wp and narrator['source_event']==work['source_event'] and narrator['global_audio_intent']==ip and narrator['original_metadata']==inputs.get('narration_metadata') and narrator['original_audio']==inputs.get('narration_audio') and narrator['actual_pcm_identity_replayed'] is True and narrator['reviewed_global_original_clock'] is True,'foreign current approved narrator scope')
                global_roles['narration_timing']=nid
            else:
                if mi is None:hold('narration','original exact aligned narrator metadata not supplied')
                else:
                    req=add('global','narrator-review',N.REQUEST,[wi,ai,mi]);global_roles['narrator_request']=req
                    if ni is not None:global_roles['narrator_successor']=add('global','narrator-return',N.NARRATOR,[req,ni])
                    else:hold('narration','exact original narrator audio source missing')
                hold('narration','independent actual original word/gap/source review and private audio proof required before measured local metric adoption')
                return result()
        else:
            need(not any(inputs.get(k) is not None for k in ('approved_narration','narration_audio','narration_metadata')),'wordless chapter must not import narrator evidence')
            np=None;nid=None
        ap,actor,aci=doc('actor_binding',A.BIND,A.BIND)
        need(actor['source_work']==wp and actor['source_event']==work['source_event'],'foreign actor intrinsic source work')
        want_props={j['subject']['source_entity'] for j in work['jobs'] if j['subject']['kind']=='prop'}
        ppi=None
        if want_props:
            pp,prop,ppi=doc('prop_binding',P.BIND,P.BIND)
            need(prop['source_work']==wp and prop['source_event']==work['source_event'] and {x['source_entity'] for x in prop['fields']}==want_props,'foreign or incomplete chapter prop intrinsic scope')
        else:need(inputs.get('prop_binding') is None,'foreign prop scope for chapter without props')
        if inputs.get('environment_binding') is None:
            docs=inputs.get('environment_documents')
            if docs:
                need(type(docs) is list and len(docs)==2*len(scenes),'exact current geometry and appearance root per scene')
                ds=[role(p,'data',source=True) for p in docs];rev=add('global','environment-review',E.REVIEW,[wi,*([nid] if nid else []),*ds]);global_roles['environment_review']=rev;global_roles['environment_return']=add('global','environment-return',E.BIND,[rev])
            hold('environment','current independently reviewed finite set and material/panel appearance documents required; exact measured clock if spoken')
            return result()
        ep,env,ei=doc('environment_binding',E.BIND,E.BIND)
        need(env['source_work']==wp and env['source_event']==work['source_event'] and env.get('narration_timing')==np and [x['anchor']['scene'] for x in env['scenes']]==[x['scene'] for x in scenes],'foreign or natural-only environment for current chapter timing')
        ids=[wi,aci,ei,*([ppi] if ppi else []),*([nid] if nid else [])]
        if inputs.get('metric_work') is None:
            global_roles['metric_work']=add('global','metric-work',M.KIND,ids)
            hold('metric','current exact registered intrinsic-to-metric procurement result required before local calibrated placements')
            return result()
        mp,metric,mwi=doc('metric_work',M.KIND,M.KIND)
        need(metric['source_work']==wp and metric['source_event']==work['source_event'] and metric['actor_binding']==ap and metric['environment_binding']==ep and metric.get('narration_timing')==np and metric['actual_source_coverage_verified'] is True and metric['production_release'] is False,'foreign current canonical chapter metric procurement')
        need(set(selected[owners[mwi][0]])==set(ids),'foreign exact current metric procurement direct inputs')
        need(metric['clock']['authority']==(NT.MEASURED if spoken else 'NEW_NATURAL_LOCAL_PROPOSAL_NOT_MEASURED_NARRATION'),'wrong source-local clock for original audio intent')
        need([s['scene'] for s in metric['scenes']]==[x['scene'] for x in scenes] and metric['scope_sha256']==X.sha({k:v for k,v in metric.items() if k!='scope_sha256'}),'metric source scene roster or seal differs')
        global_roles['metric_work']=mwi
        cast={x['source_entity']:x for x in actor['actors']};need(len(cast)==len(actor['actors']),'duplicate canonical intrinsic character')
        rr=inputs.get('metric_returns') or {};dd=inputs.get('metric_documents') or {}
        need(type(rr) is dict and type(dd) is dict and set(rr)|set(dd)<={x['scene'] for x in metric['scenes']} and not (set(rr)&set(dd)),'foreign, duplicate or conflicting local metric source role')
        modelid=role(inputs['segment_model'],'data',source=True) if inputs.get('segment_model') else None
        if modelid:need(Path(owners[modelid][1]['path']).resolve()==W.MODEL.resolve(),'foreign anatomical segment model')
        else:hold('motion','exact given anatomical segment model not registered')
        world_evidence=inputs.get('world_evidence') or {};environment_evidence=inputs.get('environment_evidence') or {}
        visual_evidence=inputs.get('visual_evidence',{})
        scene_ids=[x['scene'] for x in metric['scenes']]
        need(all(type(rows) is dict and set(rows)<=set(scene_ids) for rows in
                 (world_evidence,environment_evidence,visual_evidence)),'foreign local evidence scene scope')
        environment_roles={}
        for j in metric['scenes']:
            scene=j['scene'];rig=[];art=[];sheets=[];all_actor=[]
            for row in j['actor_intrinsics']:
                z=cast[row['source_entity']];need(all(row[k]==z[k] for k in ('canonical_entity','asset_actor','rig','sheet','articulation','pack','adoption')),'source cast role mismatch')
                rig.append(role(z['rig'],'skeleton'));art.append(role(z['articulation'],'articulation'));sheets.append(role(z['sheet'],'character-sheet'))
                all_actor.extend(role(z[k],CAB.ROLES[k]) for k in CAB.ROLES)
            need(rig and len(all_actor)==len(set(all_actor)),'missing or aliased actor calibration roles')
            if scene in rr:
                lp,ret=SP.document(rr[scene],LM.RETURN,current_pins);li=role(lp);producer(li,LM.RETURN)
                need(ret['work']==mp and ret['source_event']==work['source_event'] and ret['proof']['intent']==LM.intent(metric,j) and ret['proof']['source_plan']['plan_sha256']==j['local_plan_sha256'] and ret['production_release'] is False,'wrong exact local metric return scene/source/intent')
                if profile is not None:
                    department_orders[scene]=DO.chapter_return(work,metric,j,ret['proof']['source_plan'],profile,project,intent['narration'])
            elif scene in dd:
                docs=dd[scene];need(type(docs) is list and len(docs)>=5,'local metric needs exact supplied source root packet/geometry/calibration documents')
                ds=[role(p,'data',source=True) for p in docs]
                review=add(scene,'metric-review',LM.REVIEW,[mwi,ei,*ds,*rig,*art]);li=add(scene,'metric-return',LM.RETURN,[review])
            else:hold(scene,'exact local metric placement/support/action/rig/calibration documents or current reviewed metric return required');continue
            review=add(scene,'runtime-review',RT.REVIEW,[li]);rt=add(scene,'runtime-plan',RT.PLAN,[review]);rs=add(scene,'runtime-stage',RT.STAGE,[rt,li])
            p=add(scene,'ordinary-plan',CRO.PLAN,[rt]);layout=add(scene,'ordinary-layout',CRO.LAYOUT,[p,li]);stage=add(scene,'ordinary-stage',CRO.STAGE,[p,layout,rs])
            ab=add(scene,'ordinary-actors',CAB.MODE,[p,layout,stage,aci,*all_actor])
            z=dict(scene=scene,local_metric=li,runtime_plan=rt,plan=p,layout=layout,stage=stage,actor_binding=ab,rigs=rig,articulations=art,packs=[role(cast[a['source_entity']]['pack'],'asset-pack') for a in j['actor_intrinsics']],prop_count=len(j['prop_intrinsics']))
            if modelid:
                mov=add(scene,'motion',SOM.MOTION,[p,layout,stage,ab,*rig,*sheets,*art,modelid]);cam=add(scene,'camera',SOM.CAMERA,[p,stage,mov,ab,*rig],art);z.update(motion=mov,camera=cam)
            z['source_performance']=add(scene,'source-performance',PERF.KIND,[p,work['normalized']['id'],work['reading']['id'],ai])
            from studio import chapter_state_requests as SR
            z=SR.continue_state(add,z,scene,work['normalized']['id'],work['reading']['id'],rig,art,world_evidence.get(scene,{}),j['local_native_range'][1],hold,role,prop_count=len(j['prop_intrinsics']))
            if all(k in z for k in ('motion','actor_plan','actor_tracks','actor_visibility')):
                z['source_reaction']=add(scene,'source-reaction',REACT.MODE,[z['plan'],work['normalized']['id'],work['reading']['id'],ai,z['source_performance'],z['stage'],z['motion'],z['actor_plan'],z['actor_tracks'],z['actor_visibility'],*rig])
            else:hold(scene,'actual source-local actor state/visibility and movement required for directed reaction scope')
            # Current same-scene evidence must descend from the exact
            # *declared* local scope; arbitrary same-kind artifact IDs never
            # satisfy the picture/world/actor role. Unknown remains a hold.
            from studio import chapter_environment_requests as ER
            ev=environment_evidence.get(scene,{})
            need(type(ev) is dict and set(ev)<=set(ER.EVIDENCE_ROLES),'unknown chapter local environment evidence role')
            evidence={k:z[v] for k,v in (('world-directives','world_directives'),('actor-state-tracks','actor_tracks')) if v in z}
            for k,pin in ev.items():
                i=role(pin,ER.EVIDENCE_ROLES[k]);owner=owners[i][0]
                # Motion & source plan must be real current data ancestors,
                # not a future stage name or unrelated same-kind source.
                have=anc.get(owner,set())|{owner};expected=('plan','stage','motion','camera') if k in ('picture-plan','actor-state-tracks') else ('plan','stage','motion')
                need(all(z.get(t) in owners and owners[z[t]][0] in have for t in expected),'foreign current source-local environment evidence '+k)
                need(k not in evidence or evidence[k]==i,'current approved environment role differs from canonical continuation')
                evidence[k]=i
            environment_roles[scene]=evidence
            bindings.append(z)
        if len(bindings)==len(metric['scenes']):
            cg=add('global','source-scope',CG.MODE,[mwi,*[i for x in bindings for i in (x['runtime_plan'],x['plan'])]]);global_roles['source_scope']=cg
            if not spoken:global_roles['audio_work']=add('global','audio-work',GAW.MODE,[cg,ai])
            from studio import chapter_visual_requests as VR, chapter_scene_completion as CSCO
            records=inputs.get('scene_records',{})
            need(type(records) is dict and set(records)<=set(scene_ids),'foreign chapter completion roster')
            for z in bindings:
                scene=z['scene']
                z['audio_intent']=add(z['scene'],'audio-intent',LAI.MODE,[cg,z['plan'],ai,*([nid] if nid else [])])
                if 'motion' in z:
                    turn=world_evidence.get(z['scene'],{}).get('grounded_turn_authority')
                    z['shot_plan']=add(z['scene'],'shot-plan','shot-plan',[z['plan'],z['stage'],z['motion'],z['audio_intent']],[role(turn,'grounded-turn-force-authority')] if turn else [],dict(scoped=True))
                else:hold(z['scene'],'native motion and canonical audio intent required for shot plan')
                local=sound.extend_local_requests(add,z['scene'],work['normalized']['id'],work['reading']['id'],z)
                z.update(local['roles'])
                for message in local['holds']:hold(z['scene'],message)
                # Resolve current evidence against the *original* project.
                # Pending requests can feed declarations, never approvals.
                supplied=visual_evidence.get(scene,{})
                need(type(supplied) is dict,'exact visual evidence map required')
                env_roles=environment_roles[scene]
                if 'picture-plan' in env_roles:
                    picture=current_pins[env_roles['picture-plan']]
                    need(supplied.get('picture',picture)==picture,'conflicting environment and visual picture plans')
                    supplied=dict(supplied,picture=picture)
                visual=VR.continue_scene(add,cg,dict(z,render_mode=project.get('render_mode')),supplied,role,by,owners,selected,guards,current_pins)
                z.update(visual['roles'])
                z['current_visual']=visual['current_visual']
                for msg in visual['holds']:hold(scene,msg)
                if 'picture' in z:env_roles['picture-plan']=z['picture']
                e=ER.extend_local_requests(add,scene,work['normalized']['id'],work['source_authority']['id'],z,env_roles)
                z.update(e['roles'])
                for msg in e['holds']:hold(scene,msg)
                from studio import chapter_light_requests as LR
                lighting=LR.extend_local_requests(add,z,work,env_roles,by,owners,selected,guards,requests)
                z.update(lighting['roles'])
                for msg in lighting['holds']:hold(scene,msg)
                # continue_scene already checked these pins and their visual lineage.
                if 'background_observation' in supplied:
                    z['background_observation']=role(supplied['background_observation'],CSCO.ROLES['background_observation'])
                if 'preview_accepts' in supplied:
                    z['preview_accepts']=[role(p,CSCO.MANY['preview_accepts']) for p in supplied['preview_accepts']]
                from studio import chapter_prop_requests as PRQ
                prop=PRQ.extend_local_requests(add,z,cg,department_orders.get(scene),production,
                                               project,by,owners,selected,guards,requests,supplied)
                z.update(prop['roles'])
                for msg in prop['holds']:hold(scene,msg)
                completion=CSCO.extend_local_requests(add,z,owners,selected,guards)
                z.update(completion['roles'])
                for msg in completion['holds']:hold(scene,msg)
                if scene in records:
                    pin,record=SP.document(records[scene],CSCO.KIND,current_pins)
                    producer(role(pin,CSCO.KIND),CSCO.MODE)
                    need(pin['id']==z.get('scene_completion') and record['format']==CSCO.RULES and
                         record['scene']==scene and record['source_event']==work['source_event'] and
                         record['chapter_scope']==current_pins[cg] and record['production_release'] is False,
                         'foreign scene completion source, scene or review')
                    for name in CSCO.ROLES:
                        need(record['roles'][name]==current_pins[z[name]],'changed scene record '+name)
                    for name in CSCO.MANY:
                        need(record['roles'][name]==[current_pins[i] for i in sorted(z[name])],
                             'changed scene record roster '+name)
            whole=VR.extend_global_requests(add,cg,bindings,scene_ids)
            global_roles.update(whole['roles'])
            for msg in whole['holds']:hold('global-visual',msg)
            mix=sound.extend_global_requests(add,cg,ai,bindings,
                                            expected_scenes=[j['scene'] for j in metric['scenes']],
                                            spoken=spoken,narrator=nid,narration_audio=ni if spoken else None)
            global_roles.update(mix['roles'])
            for message in mix['holds']:hold('global-audio',message)
            if all('state_join' in z for z in bindings):global_roles['state_admission']=add('global','state-admission',GST.MODE,[cg,*[z['state_join'] for z in bindings]])
            else:hold('global-state','every local independent world/state/prop/AIR result must be complete before chapter state admission')
            from studio import chapter_final_requests as FR
            if set(records)==set(scene_ids):
                final=FR.extend_global_requests(add,global_roles,by,owners,requests)
                global_roles.update(final['roles'])
                for message in final['holds']:hold('global-final',message)
            else:
                _,missing=FR.inputs(global_roles,by,owners,requests)
                for message in missing:hold('global-final',message)
                hold('global-final','current reviewed scene records required for '+', '.join(
                    scene for scene in scene_ids if scene not in records))

        else:hold('global','every canonical scene requires its distinct current local metric/runtime/plan; no partial whole chapter aggregate')
        hold('world/visual/audio/final','actual independent local source/world/physical/art/observer/acoustic return evidence and whole-source review/mix/mux/playback remain mandatory; no arbitrary source-specific defaults')
    except SP.Missing as e:hold('source-prerequisite',e)
    return result()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--project',required=True,type=Path);p.add_argument('--inputs',required=True,type=Path);p.add_argument('--pins',required=True,type=Path);p.add_argument('--home',required=True,type=Path)
    a=p.parse_args();project=W.exact_json(a.project.read_bytes(),'declared project');inputs=W.exact_json(a.inputs.read_bytes(),'chapter continuation inputs');pins=W.exact_json(a.pins.read_bytes(),'current registered pin snapshot')
    # The operator supplies metadata envelope UTF-8 only. No artifact paths
    # are opened or inferred by the continuation planner.
    for k in ('department_profile','source_work','audio_intent','approved_narration','actor_binding','prop_binding','environment_binding','metric_work'):
        if inputs.get(k):inputs[k]=dict(pin=inputs[k]['pin'],raw=inputs[k]['raw_utf8'].encode())
    if inputs.get('metric_returns'):
        inputs['metric_returns']={k:dict(pin=v['pin'],raw=v['raw_utf8'].encode()) for k,v in inputs['metric_returns'].items()}
    print(json.dumps(continuation(project,a.home,inputs,pins),sort_keys=True,indent=2))
if __name__=='__main__':main()
