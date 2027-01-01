"""Bridge the current ordinary chapter manifest to closed continuation.

No hand-pasted metadata envelopes or inferred assets. The caller must be
the current same-process runner after current independently authorized
source/metadata gates. A fresh process with only stored PASS rows is not
authority. This function never runs a worker or provider and does not open
audio/image/film bytes for discovery. Actual current authorized source and
lineage checks may hash relevant source roots as the existing runner does.
"""
from pathlib import Path
from studio import chapter_pipeline_requests as CP,production_contract as PC,policy as PL,run as RUN,media_authority as MA,lineage as LN
from finish import production_cels as CEL
from motion import worker as W
from manifest import Manifest,record_fingerprint,dependency_refs
from series import chapter_scene_asset_source as C
from assets import chapter_scene_design_dispatch as DD,chapter_scene_actor_intrinsic as A
from world import chapter_scene_prop_intrinsic as P,chapter_environment_intrinsic as E
from plan import chapter_scene_intrinsic_metric_work as M
from narration import chapter_scene_narration_record as N
from motion import chapter_scene_local_metric as LM
FORMAT='chapter-registered-continuation-1';MAX_JSON=32*1024*1024
need=CP.need

def held(reason):
    return dict(format=FORMAT,status='HELD_CURRENT_SOURCE_OR_METADATA_VERIFICATION',reason=str(reason)[:400],holds=[dict(scope='current-registered-source',reason=str(reason)[:400])],requests=[],project=None,can_execute=False,production_release=False)

def documents(roots,kind):
    """Filter by packet type before inspecting its fields.

    Other authorized roots include untagged locator maps, field evidence
    and signed wrappers. Keep those by ID for exact reference checks.
    """
    return ((i,d) for i,d in roots.items() if d.get('format')==kind)

def visual_sources(pins,owners,roots,json_roots):
    """Identify immutable tool roots by signed role and model schema only."""
    from studio import chapter_visual_requests as VR
    tools={}
    for key in sorted(VR.SOURCE_ROLES):
        kind=VR.INPUT_ROLES[key]
        ids=[i for i,p in pins.items() if p['kind']==kind and i in roots and owners[i][1].get('source')]
        if key=='painter_model':
            ids=[i for i in ids if json_roots.get(i,{}).get('format')==CEL.CEL.MODEL]
            for i in ids:
                d=json_roots[i]
                need(set(d)=={'format','provider','model','version','adapter'} and
                     all(type(v) is str and v.strip() for v in d.values()),'invalid explicit painter model')
        need(len(ids)<=1,'ambiguous current chapter visual source '+key)
        if ids:
            i=ids[0]
            need(owners[i][1].get('hash')==pins[i]['sha256'] and
                 all(roots[i].get(k)==v for k,v in pins[i].items()),'stale current visual source '+key)
            tools[key]=i
    return tools


def visual_selection(local,by,owners,selected,pins):
    """Resolve local IDs from selected data edges. No receipt or grant here."""
    from functools import lru_cache
    from studio import chapter_visual_requests as VR
    def parents(i):
        return [p for p,(_,o) in selected[owners[i][0]].items() if o['kind']!='code']
    plan,stage,motion,camera=(local[k] for k in ('plan','stage','motion','camera'))
    need(plan in parents(stage) and {plan,stage}<=set(parents(motion)) and
         {plan,stage,motion}<=set(parents(camera)),'foreign current chapter scene geometry')
    shots=[]
    for i,p in pins.items():
        if p['kind']!='shot-plan' or motion not in parents(i):continue
        ids=parents(i);sid,_=owners[i];st=by[sid]
        need(len(ids)==4 and ids[:3]==[plan,stage,motion] and owners[ids[3]][1]['kind']==CP.LAI.KIND
             and plan in parents(ids[3]) and RUN.coordinator_mode(by[owners[ids[3]][0]])==CP.LAI.MODE,
             'foreign selected chapter shot plan or local audio intent')
        worker,_,makes=CP.DG.declaration('shot-plan',sid,dict(output_id=i,scoped=True))
        need(st['run']==['{py}',worker,'--inputs','{inputs}','--output','{stage}','--output-id',i]
             and st['makes']==makes and not st.get('diagnostic'),'wrong current chapter shot producer')
        shots.append(i)
    need(len(shots)<=1,'ambiguous current chapter shot plan')
    if not shots:return None,{}
    shot=shots[0]
    # Do not cross the shared chapter scope into all other scenes' plans.
    stop={'motion','camera','shot-plan','plan-2','stage',CP.CG.KIND}
    @lru_cache(None)
    def anchors(i):
        result=set()
        for p in parents(i):
            kind=owners[p][1]['kind']
            if kind not in stop:result.update(anchors(p))
            elif kind!=CP.CG.KIND:result.add(p)
        return result
    kinds={kind:key for key,kind in VR.INPUT_ROLES.items() if key not in VR.SOURCE_ROLES}
    found={}
    for i,p in pins.items():
        kind=p['kind']
        if kind not in kinds:continue
        actual=anchors(i)
        if not actual.intersection((motion,camera,shot)):continue
        sid,o=owners[i];st=by[sid]
        key='video_'+str(o.get('fps')) if kind=='video' else kinds[kind]
        need(key in VR.INPUT_ROLES and len(st.get('makes',()))==1 and not st.get('diagnostic'),
             'foreign visual delivery rate, draft or producer')
        expected={motion,shot} if key in ('xsheet','sound_plan') else {motion,camera,shot}
        need(expected<=actual<={plan,stage,motion,camera,shot},'foreign or missing selected scene, camera or shot '+key)
        if key in ('xsheet','picture'):
            mode=VR.NP.MODES[0 if key=='xsheet' else 1]
            need(st['run']==['{py}',VR.NP.WORKER,'--mode',mode,'--inputs','{inputs}',
                             '--output','{stage}','--output-id',i] and
                 st['makes']==[VR.NP.declaration(mode,i,True)],'foreign chapter exposure/picture producer')
        elif key=='sound_plan':
            need(RUN.articulation_guard_worker(st)=='sound-plan','foreign chapter sound plan')
        else:
            need(RUN.coordinator_mode(st) in VR.PRODUCERS.get(key,(kind,)),'wrong visual producer '+key)
        if key in VR.MANY_ROLES:found.setdefault(key,[]).append(i)
        else:
            need(key not in found,'ambiguous current chapter visual '+key)
            found[key]=i
    if 'preview_accepts' in found:
        need('guide' in found,'current numerical guide missing before drawing previews')
        VR.preview_sources(found['preview_accepts'],found['guide'],owners,parents)
    return shot,found


def visual_lineage(ids,records,pins,owners,by,selected,guards):
    """Check input identity and classification independently of receipt hashes.

    The runner appends implementation code automatically. A code dependency
    is still checked for freshness but cannot fill a selected data role.
    """
    pending=list(ids);seen=set();derived=[]
    while pending:
        i=pending.pop()
        if i in seen:continue
        seen.add(i)
        a=records[i]
        need(a['id']==i and a.get('draft') is False and record_fingerprint(a)==a['fp'],
             'stale or draft visual dependency '+i)
        for ref in dependency_refs(a):
            need(all(records[ref['id']].get(k)==v for k,v in ref.items()),'stale visual dependency pin '+i)
            pending.append(ref['id'])
        if a['kind']=='code':continue
        need(i in pins and pins[i]==CEL.pin(a),'missing or stale registered visual pin '+i)
        sid,o=owners[i];st=by[sid]
        need(o['kind']==a['kind'] and not st.get('diagnostic'),'wrong or diagnostic visual dependency '+i)
        if o.get('source'):
            need(not dependency_refs(a),'derived record cannot supply a visual root')
            continue
        want=[k for k,(_,v) in selected[sid].items() if v['kind']!='code']
        guard_ids={k for k,(_,v) in guards[sid].items() if v['kind']!='code'}
        need([r['id'] for r in a['parents'] if records[r['id']]['kind']!='code']==want and
             {r['id'] for r in a.get('guard_parents',[]) if records[r['id']]['kind']!='code'}==guard_ids,
             'registered selected or guard inputs differ from visual project '+i)
        derived.append(i)
    return derived


def registered_visual(m,project,local,pins,by,owners,selected,guards,roots,json_roots):
    """Only discover by role. Receipt replay can hash private version files."""
    MA.active(C.WORK)
    shot,found=visual_selection(local,by,owners,selected,pins)
    if not shot:return {}
    found.update(visual_sources(pins,owners,roots,json_roots))
    ids=[shot,*local.values()]
    for value in found.values():ids.extend(value if type(value) is list else [value])
    products=visual_lineage(ids,m.d['artifacts'],pins,owners,by,selected,guards)
    # Require the exact signed scope for every private producer before
    # lineage or witness replay can hash any private version files.
    private=sorted(sid for sid in {owners[i][0] for i in products}
                   if RUN.coordinator_mode(by[sid]) in RUN.MEDIA_MODES)
    if private:
        st=by[private[0]]
        signed=MA.require(m,project,RUN.coordinator_mode(st),st['makes'])
        covered={row['id']:row for row in signed['stages']}
        required=MA.roster(project,private,RUN.coordinator_mode,RUN.MEDIA_MODES)
        need(all(covered.get(row['id'])==row for row in required),'private visual stage outside exact owner scope')
    for i in products:
        need(LN.proven(m,i,by[owners[i][0]]),'current visual producer receipt missing or wrong '+i)
    CEL.approved(None,m,ids)
    return {k:([pins[i] for i in v] if type(v) is list else pins[v]) for k,v in found.items()}


def discover(m,project,home,*,root=CP.ROOT):
    """Resolve exact current metadata and source roles inside existing
    independently signed private graph scope; no automatic permission.

    Only approved current derived envelopes with same-process witnessed
    gates and exact actual lineage receipts qualify. Supplied source
    documents are authorized immutable declared JSON roots. Audio bytes,
    pixel data and executable source contents are never opened here.
    """
    home,root=Path(home).resolve(),Path(root).resolve()
    by,out,_,anc,selected,guards=PC.project_structure(project,PL.POLICY,root,home)
    owners={x['id']:(i,x) for i,rows in out.items() for x in rows}
    R=m.d['artifacts']
    roster=[i for i,a in R.items() if a.get('kind')==C.WORK and a.get('draft') is False and i in owners and RUN.coordinator_mode(by[owners[i][0]])==C.WORK]
    if len(roster)!=1:return held('one exact current independently reviewed canonical chapter source-work record required')
    wi=roster[0];inputs={};holds=[];pins={}
    try:
        # MA.stage_scope authenticates actual owner graph before any source
        # metadata access. Existing source_ok replays current immutable source
        # inputs, which requires separate private read permission.
        with MA.stage_scope(m,project,C.WORK,C.declaration(C.WORK,wi)):
            MA.active(C.WORK);need(m.source_ok(),'current exact original source grant required')
            live=Manifest(m.path,project=m.project,trust=m.trust);need(live.d==m.d,'current manifest changed')
            roots={x['id']:x for x in m.d['source']['scope']['inputs']}
            # Exact current role/lineage pins; source bytes have already been
            # checked under the current signed source scope. Unrelated or
            # stale outputs must not be eligible for a continuation.
            for i,a in R.items():
                if i not in owners or a.get('draft') is not False:continue
                try:
                    need(a['kind']==owners[i][1]['kind'] and a['fp']==record_fingerprint(a),'stale declared artifact')
                    deps=dependency_refs(a)
                    need(all(r['id'] in R and all(r[k]==R[r['id']][k] for k in ('version','fp','sha256')) for r in deps),'stale exact parent pin')
                    pins[i]=CEL.pin(a)
                except (ValueError,TypeError,KeyError,AttributeError):continue
            def current(i,kind,mode=None):
                need(i in pins and pins[i]['kind']==kind,'missing current exact declared '+kind)
                sid,o=owners[i];st=by[sid]
                if mode:
                    need(RUN.coordinator_mode(st)==mode and LN.proven(m,i,st),'current exact trusted coordinator lineage receipt required: '+i)
                else:need(i in roots and o.get('source') and all(pins[i][k]==roots[i][k] for k in ('id','kind','sha256','fp','version')),'source role outside current immutable owner scope: '+i)
                return pins[i]
            def envelope(i,kind,mode=None):
                p=current(i,kind,mode)
                # Current machine gates must be freshly witnessed in this
                # process. No default PASS or recorded-only source approval.
                CEL.approved(None,m,[i])
                f=m.file(i);need(f.resolve()==f.absolute() and f.is_file() and f.stat().st_size<=MAX_JSON and f.suffix.lower()=='.json','bounded current JSON metadata only')
                raw=f.read_bytes();need(W.sha(raw)==p['sha256'],'current metadata bytes changed')
                return dict(pin=p,raw=raw),W.exact_json(raw,'current authorized chapter metadata')
            source,work=envelope(wi,C.WORK,C.WORK);inputs['source_work']=source;wp=source['pin']
            need(work['source_event']==m.d['source']['event'] and work['format']==C.WORK_RULE and work['production_release'] is False,'foreign current canonical source-work')
            def unique_source(kind):
                ids=[i for i,p in pins.items() if p['kind']==kind and i in roots and owners[i][1].get('source')]
                if len(ids)>1:holds.append('ambiguous current source root '+kind);return None
                return current(ids[0],kind) if ids else None
            def descendants(kind,ancestor):
                return [i for i,p in pins.items() if p['kind']==kind and ancestor in m._upstream(i)]
            def latest(key,kind,mode,ancestor,predicate):
                good=[]
                for i in descendants(kind,ancestor):
                    try:
                        e,d=envelope(i,kind,mode)
                        if predicate(d):good.append((e,d))
                    except (ValueError,OSError,KeyError,TypeError) as ex:holds.append('current '+kind+' gate/receipt unavailable: '+str(ex)[:160])
                need(len(good)<=1,'ambiguous current independently reviewed '+kind)
                if good:inputs[key]=good[0][0];return good[0][1]
                return None
            profiles=[i for i,(sid,o) in owners.items() if sid=='src-department-profile']
            if profiles:
                need(len(profiles)==1,'ambiguous current department profile')
                inputs['department_profile'],_=envelope(profiles[0],'data')
            ai=unique_source('audio-intent')
            if ai:
                e,intent=envelope(ai['id'],'audio-intent');inputs['audio_intent']=e
                if intent['narration']=='spoken':
                    for k,kind in (('narration_metadata',N.R.SOURCE),('narration_audio',N.AUDIO)):
                        p=unique_source(kind)
                        if p:inputs[k]=p
                    latest('approved_narration',N.NARRATOR,N.NARRATOR,wi,lambda x:x['work']==wp and x['source_event']==work['source_event'])
            actor=latest('actor_binding',A.BIND,A.BIND,wi,lambda x:x['source_work']==wp and x['source_event']==work['source_event'])
            prop=latest('prop_binding',P.BIND,P.BIND,wi,lambda x:x['source_work']==wp and x['source_event']==work['source_event'])
            timing=inputs.get('approved_narration',{}).get('pin')
            env=latest('environment_binding',E.BIND,E.BIND,wi,lambda x:x['source_work']==wp and x['source_event']==work['source_event'] and x.get('narration_timing')==timing)
            metric=latest('metric_work',M.KIND,M.KIND,wi,lambda x:x['source_work']==wp and x['source_event']==work['source_event'] and x.get('narration_timing')==timing and inputs.get('environment_binding') and x['environment_binding']==inputs['environment_binding']['pin'])
            # Existing current signed design selection is recovered from the
            # exact source request rather than asking for each component/job.
            requests=descendants(DD.REQUEST,wi)
            need(len(requests)<=1,'ambiguous current canonical chapter design request')
            if requests and actor is None:
                i=requests[0]
                try:
                    e,d=envelope(i,DD.REQUEST,DD.REQUEST)
                    ov=m.verdict(i,DD.OWNER,DD.OWNER+'-1');rv=m.verdict(i,DD.REVIEW,DD.REVIEW+'-1')
                    if ov and rv:
                        from studio.art_terminal_verifier import signed
                        o=signed(m,R[i],DD.OWNER,DD.OWNER+'-1','owner');r=signed(m,R[i],DD.REVIEW,DD.REVIEW+'-1','reviewer')
                        need((o['by'],o['key_id'])==DD.RI.source_owner(m),'foreign owner design selection');DD.RI.distinct(m,r,[DD.RI.source_owner(m)])
                        packet=o['evidence'][0]['packet'];need(o['evidence']==DD.owner_evidence(packet) and r['evidence']==DD.reviewer_evidence(packet),'foreign signed chapter design scope')
                        inputs['design_selection']=sorted(DD.packet_shape(packet,d,e['pin']))
                except (ValueError,TypeError,KeyError,OSError) as ex:holds.append('current independent design selection remains held: '+str(ex)[:160])
            # Resolve approved calibration roots by actual typed source
            # packet shape/scene. No source media/executable inspection.
            json_roots={}
            for i,p in pins.items():
                if p['kind']!='data' or i not in roots or not owners[i][1].get('source'):continue
                f=m.file(i)
                if f.suffix.lower()!='.json' or not f.is_file() or f.stat().st_size>MAX_JSON:continue
                try:
                    current(i,'data');raw=f.read_bytes();need(W.sha(raw)==p['sha256'],'source metadata root changed')
                    d=W.exact_json(raw,'authorized chapter documentary metadata')
                    if type(d) is dict:json_roots[i]=d
                except (ValueError,OSError,TypeError,KeyError):continue
            if env is None:
                ds=[]
                timing_sha=W.exact_json(inputs['approved_narration']['raw'],'current chapter timing')['timing']['timing_sha256'] if timing else None
                for s in work['scene_scope']['scenes']:
                    for kind in (E.GEOMETRY,E.APPEARANCE):
                        hits=[i for i,d in documents(json_roots,kind)
                              if d.get('anchor',{}).get('request_sha256')==work['scene_scope']['request_sha256']
                              and d['anchor'].get('scene')==s['scene']
                              and d['anchor'].get('narration_timing_sha256')==timing_sha]
                        if len(hits)==1:ds.append(pins[hits[0]])
                        else:holds.append('missing/ambiguous current '+kind+' document for '+s['scene'])
                if len(ds)==2*len(work['scene_scope']['scenes']):inputs['environment_documents']=ds
            if metric is not None:
                returns={};docs={};mp=inputs['metric_work']['pin']
                for j in metric['scenes']:
                    seen=[]
                    for i in descendants(LM.RETURN,mp['id']):
                        try:
                            e,d=envelope(i,LM.RETURN,LM.RETURN)
                            if d['work']==mp and d['proof']['intent']==LM.intent(metric,j):seen.append(e)
                        except (ValueError,KeyError,TypeError,OSError) as ex:holds.append('local metric return held: '+str(ex)[:120])
                    need(len(seen)<=1,'ambiguous current exact local metric return: '+j['scene'])
                    if seen:returns[j['scene']]=seen[0];continue
                    packets=[(i,d) for i,d in documents(json_roots,LM.PACKET) if d.get('intent')==LM.intent(metric,j)]
                    if len(packets)!=1:holds.append('missing/ambiguous exact local metric packet '+j['scene']);continue
                    i,d=packets[0];ids=[i,d['kit'],d['binding'],d['claims'],*d['calibrations']]
                    if len(ids)==len(set(ids)) and all(x in pins and x in roots and pins[x]['kind']=='data' for x in ids):docs[j['scene']]=[current(x,'data') for x in ids]
                    else:holds.append('exact local metric packet data roots missing or aliased '+j['scene'])
                inputs.update(metric_returns=returns,metric_documents=docs)
                model=[p for i,p in pins.items() if p['kind']=='data' and i in roots and owners[i][1].get('source') and Path(owners[i][1]['path']).resolve()==W.MODEL.resolve()]
                if len(model)==1:inputs['segment_model']=model[0]
                # Automatically group exact independently supplied world review
                # packets by their current canonical local role pins, not by
                # string/filename guesses. Missing review remains a named hold.
                from studio import chapter_scene_ordinary as CRO
                from motion import chapter_scene_runtime as RT,scene_ordinary_motion as SOM
                from world import source_proof as WSP,continuity_authority as CA,prop_production as PPP,air_model_qualification as AIR
                we={};ee={};ve={}
                def exact_ref(p):
                    need(type(p) is dict and p.get('id') in pins and p==pins[p['id']],'current evidence packet contains stale/foreign role ref')
                    return p
                def raw_ref(p):
                    p=exact_ref(p);current(p['id'],'data');need(p['id'] in json_roots,'exact current authorized raw JSON source role required');return p
                def choose_stage(kind,mode,ancestor):
                    xs=[i for i in descendants(kind,ancestor) if RUN.coordinator_mode(by[owners[i][0]])==mode and LN.proven(m,i,by[owners[i][0]])]
                    need(len(xs)<=1,'ambiguous exact current '+mode+' artifact')
                    if xs:
                        CEL.approved(None,m,xs);return pins[xs[0]]
                    return None
                def unique_packet(rows,scene,label):
                    if len(rows)>1:holds.append('ambiguous '+label+' packet '+scene);return None
                    return rows[0] if rows else None
                for j in metric['scenes']:
                    scene=j['scene'];rt=[]
                    for i in descendants(RT.PLAN,mp['id']):
                        try:
                            e,d=envelope(i,RT.PLAN,RT.PLAN)
                            if d['scope']['scene']==scene:rt.append(e['pin'])
                        except (ValueError,OSError,TypeError,KeyError):continue
                    if len(rt)!=1:
                        holds.append('current approved local runtime plan pending '+scene)
                        continue
                    try:
                        plan=choose_stage('plan-2',CRO.PLAN,rt[0]['id'])
                        if plan is None:continue
                        st=choose_stage('stage',CRO.STAGE,plan['id'])
                        mov=choose_stage('motion',SOM.MOTION,plan['id'])
                        cam=choose_stage('camera',SOM.CAMERA,plan['id'])
                        if st is None or mov is None or cam is None:continue
                        state={};environment={}
                        try:
                            local=dict(plan=plan['id'],stage=st['id'],motion=mov['id'],camera=cam['id'])
                            evidence=registered_visual(m,project,local,pins,by,owners,selected,guards,roots,json_roots)
                            if evidence:ve[scene]=evidence
                        except (ValueError,TypeError,KeyError,AttributeError,OSError) as ex:
                            holds.append('current visual evidence held '+scene+': '+str(ex)[:160])
                        # Distinct continuity author/reviewer packet directly
                        # binds current plan/stage and immutable raw authoring.
                        ca=unique_packet([(i,d) for i,d in json_roots.items() if isinstance(d.get('subject'),dict) and d['subject'].get('format')==CA.APPROVED_FORMAT and d['subject'].get('source_event')==work['source_event'] and d['subject'].get('roles',{}).get('plan')==plan and d['subject']['roles'].get('stage')==st],scene,'continuity author')
                        if ca:
                            i,d=ca;raw=raw_ref(d['subject']['roles']['raw']);state.update(continuity_author_source=raw,continuity_author_review=pins[i])
                        # WSP current signed source claim packets contain exact
                        # selected support evidence refs, not inferred materials.
                        for rawformat,key in (('world-directives-1','world_directive'),('wind-authoring-1','wind')):
                            hits=[]
                            for i,d in documents(json_roots,WSP.NATIVE_FORMAT):
                                if d.get('context',{}).get('plan')!=plan or d['context'].get('stage')!=st or d['context'].get('motion')!=mov or d['context'].get('story')!=work['normalized'] or d.get('reading')!=work['reading']:continue
                                raw=raw_ref(d['raw'])
                                if json_roots[raw['id']].get('format')!=rawformat:continue
                                support={}
                                for c in d['claims']:
                                    p=exact_ref(c['evidence']['artifact'])
                                    if p==work['normalized']:continue
                                    if p['kind']=='data':raw_ref(p)
                                    else:need(p['kind'] in ('character-sheet','asset-catalog'),'foreign design source evidence kind');CEL.approved(None,m,[p['id']])
                                    support[p['id']]=p
                                hits.append((i,raw,[support[k] for k in sorted(support)]))
                            selected_packet=unique_packet(hits,scene,key)
                            if selected_packet:
                                i,raw,support=selected_packet
                                state.update({key+'_authoring_source' if key=='wind' else key+'_source':raw,key+'_review':pins[i],key+'_support':support})
                        airs=[]
                        for i,d in documents(json_roots,AIR.PACKET):
                            p=d.get('request')
                            if not isinstance(p,dict) or p.get('id') not in pins or mov['id'] not in m._upstream(p['id']):continue
                            exact_ref(p);refs=[raw_ref(x) for x in d['references']];field=[v for v in refs if json_roots[v['id']].get('format')==AIR.FIELD];materials=[v for v in refs if json_roots[v['id']].get('format')==AIR.REFERENCE]
                            need(len(field)==1 and len(field)+len(materials)==len(refs),'foreign AIR field/material source review')
                            airs.append((i,field[0],materials))
                        packet=unique_packet(airs,scene,'AIR')
                        if packet:
                            i,field,materials=packet;state.update(air_review_packet=pins[i],air_field_reference=field,air_material_references=materials)
                        props=[]
                        for i,d in documents(json_roots,PPP.FORMAT):
                            if d.get('roles',{}).get('plan')!=plan or d['roles'].get('stage')!=st or d['roles'].get('motion')!=mov or d['roles'].get('camera')!=cam:continue
                            mm={};aa={}
                            for p in d['measurements'].values():
                                p=raw_ref(p);mm[p['id']]=p
                                for o in json_roots[p['id']]['source_observations']:
                                    o=raw_ref(o);mm[o['id']]=o
                            for Art in d['art'].values():
                                for p in Art:
                                    p=exact_ref(p);need(p['kind'] in ('asset-pack','environment-prop-rgba'),'foreign prop visual source');CEL.approved(None,m,[p['id']]);aa[p['id']]=p
                            props.append((i,[mm[k] for k in sorted(mm)],[aa[k] for k in sorted(aa)]))
                        packet=unique_packet(props,scene,'prop continuity')
                        if packet:
                            i,mm,aa=packet;state.update(prop_review_packet=pins[i],prop_measurements=mm,prop_art=aa)
                        # Existing approved local downstream role pins. Exact
                        # same-scene plan/stage/motion/camera ancestry required.
                        # The picture is supplied only by the checked visual route.
                        for kind in ('world-directives','actor-state-tracks'):
                            xs=[i for i in descendants(kind,plan['id']) if st['id'] in m._upstream(i) and mov['id'] in m._upstream(i) and (kind=='world-directives' or cam['id'] in m._upstream(i))]
                            if len(xs)==1:
                                CEL.approved(None,m,xs);environment[kind]=pins[xs[0]]
                            elif len(xs)>1:holds.append('ambiguous exact same-scene '+kind+' '+scene)
                        if state:we[scene]=state
                        if environment:ee[scene]=environment
                    except (ValueError,TypeError,KeyError,AttributeError,OSError) as ex:holds.append('local exact state/environment review held '+scene+': '+str(ex)[:120])
                inputs.update(world_evidence=we,environment_evidence=ee,visual_evidence=ve)
                from studio import chapter_scene_completion as CSCO
                records={}
                for i in descendants(CSCO.KIND,mp['id']):
                    try:
                        with MA.stage_scope(m,project,CSCO.MODE,CSCO.declaration(i)):
                            evidence,record=envelope(i,CSCO.KIND,CSCO.MODE)
                            need(record['format']==CSCO.RULES and record['source_event']==work['source_event']
                                 and record['production_release'] is False,'stale or foreign chapter scene record')
                            scene=record['scene']
                    except (CEL.Hold,ValueError,TypeError,KeyError,OSError,MA.Refused) as error:
                        holds.append('scene record is not current '+i+': '+str(error)[:160])
                        continue
                    need(scene not in records,'duplicate approved scene completion')
                    records[scene]=evidence
                inputs['scene_records']=records

            from studio import provider_tool_inputs as PTI
            scoped=PTI.chapter_tools(by,owners,pins,home,current=current)
            plan=CP.continuation(project,home,inputs,pins,root=root)
            from studio import department_stage_bindings as DB
            plan=DB.registered(plan,home,work,pins,json_roots,R,envelope,unique_source)
            from studio import chapter_light_requests as LR
            plan=LR.registered(m,project,plan,work,pins,envelope)
            from studio import chapter_environment_returns as CER
            def environment_source(kind):
                if scoped is None:return None
                return PTI.environment_tools(scoped)[kind]
            plan=CER.registered(m,project,plan,home,pins,envelope,environment_source)
            from studio import chapter_prop_requests as PRQ
            plan=PRQ.registered(m,project,plan,home,pins,envelope)
            from studio import chapter_frame_requests as FR
            plan=FR.registered(m,project,plan,home,pins,envelope,unique_source)
            need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d and m.source_ok(),'registered chapter source changed during discovery')
    except (ValueError,OSError,TypeError,KeyError,AttributeError,MA.Refused,CEL.Hold) as e:return held(e)
    plan['holds'] += [dict(scope='registered-discovery',reason=x) for x in holds]
    plan['registered_discovery_holds']=holds;plan['registered_source_event']=m.d['source']['event'];plan['registered_source_grant_verified']=True
    return plan

def continuation_registered(m,project,home,*,root=CP.ROOT):
    return discover(m,project,home,root=root)
