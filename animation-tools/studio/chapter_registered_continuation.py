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
                we={};ee={}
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
                        for kind in ('picture-plan','world-directives','actor-state-tracks'):
                            xs=[i for i in descendants(kind,plan['id']) if st['id'] in m._upstream(i) and mov['id'] in m._upstream(i) and (kind=='world-directives' or cam['id'] in m._upstream(i))]
                            if len(xs)==1:
                                CEL.approved(None,m,xs);environment[kind]=pins[xs[0]]
                            elif len(xs)>1:holds.append('ambiguous exact same-scene '+kind+' '+scene)
                        if state:we[scene]=state
                        if environment:ee[scene]=environment
                    except (ValueError,TypeError,KeyError,AttributeError,OSError) as ex:holds.append('local exact state/environment review held '+scene+': '+str(ex)[:120])
                inputs.update(world_evidence=we,environment_evidence=ee)

            need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d and m.source_ok(),'registered chapter source changed during discovery')
    except (ValueError,OSError,TypeError,KeyError,AttributeError) as e:return held(e)
    plan=CP.continuation(project,home,inputs,pins,root=root)
    plan['holds'] += [dict(scope='registered-discovery',reason=x) for x in holds]
    plan['registered_discovery_holds']=holds;plan['registered_source_event']=m.d['source']['event'];plan['registered_source_grant_verified']=True
    return plan

def continuation_registered(m,project,home,*,root=CP.ROOT):
    return discover(m,project,home,root=root)
