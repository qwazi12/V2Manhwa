"""Manual generated C2/C3 measurement and separately scoped observation review.

No candidate image decoding, measurement generation, provider, or art
approval. The independent reviewer supplies their own actual observations;
the ordinary signed media stage must validate real pixels, and the owner
decision / downstream fresh gate replays remain separate.
"""
import argparse,copy,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path[:0]=[str(ROOT/'studio'),str(ROOT)]
from manifest import Manifest,record_fingerprint,dependency_refs
from studio import production_launch as LA,media_authority as MA,signer as SG
from finish import production_cels as PC,cel_review_identity as RI
from assets import generated_design_observation as GO,design_adoption as DA,component_catalog as CC,design_dispatch as DD,design_returns as DR,design_review_identity as DI,design_jobs as DJ,original_authoring as OA
from character import sheet as SH
from motion import worker as W
from studio.art_terminal_verifier import signed
import run as RUN,lineage as LN,gateset as GS,policy as PL
RULES='native-design-independent-review-work-order-1'
OBS={GO.C2:(DA.OBS_KIND,'design-observation-data',DA.OBS_RULES,'CDO-01','design-observation-review','design-observation-review-1'),
     GO.C3:(CC.OBS_KIND,'component-observation-data',CC.OBS_RULE,'CCO-01','component-observation-review','component-observation-review-1')}

def need(ok,msg):
    if not ok:raise ValueError(msg)

def target(m,project_path,project_sha,i):
    p,raw=LA.pinned(project_path,project_sha);P,_,out=RUN.load(p,m.root,expected_project_sha=project_sha);need(P['name']==m.project and Path(out)==m.root,'foreign actual design project')
    rows=[s for s in P['stages'] if any(o['id']==i for o in s.get('makes',[]))];need(len(rows)==1,'exact future/current generated observation stage required')
    st=rows[0];mode=RUN.coordinator_mode(st);need(mode in GO.MODES and not st.get('diagnostic') and st['makes']==[GO.declaration(mode,i)],'not exact native generated observation declaration')
    # Before any candidate/source metadata or byte integrity lookup.
    MA.active(mode);MA.require(m,P,mode,st['makes'][0]);RI.source_owner(m)
    _,_,_,required,loose=LN.required(p,m.root);e=required[i];need(e['st']==st and not any(z[0]==st['id'] for z in loose),'future observation not exact current declared selected/guard scope')
    from studio import typed_actor_requests as TA, typed_actor_inputs as AI
    if TA.shared(st['inputs'],mode):
        AI.check_declaration(P,st)
    return p,raw,P,mode,st,e,required

def current_scope(m,required,e):
    A=m.d['artifacts'];selected=sorted(e['inputs']);guards=sorted(e.get('guards',set()));need(not set(selected)&set(guards),'foreign overlapping guard selection')
    allids=set(selected+guards)
    for i in list(allids):allids.update(m._all_upstream(i))
    for i in allids:
        need(i in A,'missing current declared source/code root; use media_preflight.prepare then obtain fresh actual owner source/media approval')
        a=A[i];need(not a['draft'] and record_fingerprint(a)==a['fp'],'stale/draft current observation source ancestor')
        for r in dependency_refs(a):need(all(r[k]==A[r['id']][k] for k in ('id','version','fp','sha256')),'stale current selected/guard reference')
        # Actual exact producer/given declarations. No pixel reading.
        q=required.get(i);need(q is not None and q['kind']==a['kind'],'foreign source to exact pinned project')
        if q['file'] is None:
            need(set(PC.selected(a))==q['inputs'] and set(PC.guarded(a))==q.get('guards',set()) and LN.proven(m,i,q['st']),'foreign stale original immutable producer receipt')
        else:need(not dependency_refs(a) and m.file(i).resolve()==q['file'].resolve(),'foreign registered source path')
    return {i:(m.file(i),A[i]) for i in allids},selected,guards

def machine(m,a,gate,version,rule,fn):
    route=GS.routed(a['kind'],gate);v=m.verdict(a['id'],gate,version)
    need(route and route[0] is fn and v and v['verdict']=='PASS' and v['tool']==gate+'@'+GS.ident(route[1]) and v['sha256']==a['sha256'],'actual exact recorded independent technical gate missing')
    rows=v['evidence'];need(len(rows)==1 and rows[0]['rule']==rule and rows[0]['units']==[a['id']] and rows[0]['verdict']=='PASS' and rows[0]['evidence']['kind']=='measured' and all(rows[0]['evidence'].get(k)==a[vk] for k,vk in [('artifact','id'),('sha256','sha256'),('version','version'),('fingerprint','fp')]),'current independent technical scope not complete')
    return v

def roles(m,rec,selected,mode):
    from studio import typed_actor_requests as TA
    data=[i for i in selected if rec[i][1]['kind']!='code'];ci=DA._role(rec,data,DR.PACK_KIND);ji=DA._role(rec,data,DD.JOB_KIND)
    pack=RI.metadata(m,rec[ci][1]);jobs=RI.metadata(m,rec[ji][1])
    need(pack['format']==DR.PACK_FORMAT and pack['job_set']==PC.pin(rec[ji][1]) and pack['art_approved'] is False and pack['production_release'] is False and jobs['format']==DD.FORMAT,'actual distinct current returned generated candidate work order/pack required')
    other=None;sheet=None;rig=None
    if mode==GO.C3:
        sheet=DA._role(rec,data,'character-sheet');rig=DA._role(rec,data,'skeleton')
        need(set(data)=={ci,ji,sheet,rig},'foreign extra/missing exact directional component source roles')
        S=RI.metadata(m,rec[sheet][1]);K=RI.metadata(m,rec[rig][1]);basis=jobs['component_basis']
        need(basis['sheet']==PC.pin(rec[sheet][1]) and basis['skeleton']==PC.pin(rec[rig][1]),'current component geometry differs from selected C2 sheet/rig')
        from assets.design_paths import scoped_base
        dp=(scoped_base(S,rec[sheet][0].parent,m.root)/S['design_set']['file']).resolve();match=[i for i in m._upstream(sheet) if i in rec and rec[i][0]==dp and rec[i][1]['sha256']==S['design_set']['sha256']]
        need(len(match)==1,'exact selected current C2 design metadata missing')
        D=RI.metadata(m,rec[match[0]][1]);need(SH.approval_state(S,D,m.trust)[0]=='approved','current actual signed C2 source sheet required')
        other=(S,K,D)
    elif TA.shared(data,mode):
        other=TA.original(m,rec,data)
    elif any(rec[i][1]['kind']=='original-story-source-record' for i in data):
        si=DA._role(rec,data,'original-story-source-record');ai=DA._role(rec,data,OA.KIND);src=RI.metadata(m,rec[si][1]);intent=RI.metadata(m,rec[ai][1]);pi=src['source']['id']
        need(set(data)=={ci,ji,si,ai,pi} and src['source']=={k:DJ.pin(m,pi)[0][k] for k in src['source']} and src['source_artwork'] is False and intent['source']==src['source'] and intent['source_record']==DJ.pin(m,si)[0],'wrong actual original source/intent references')
        other=dict(source_record=DJ.pin(m,si)[0],source=src['source'],intent=DJ.pin(m,ai)[0],subjects=intent['subjects'])
    else:
        si=DA._role(rec,data,'chapter-source-record');src=RI.metadata(m,rec[si][1]);pi=src['package']['id'];need(set(data)=={ci,ji,si,pi} and src['package']=={k:DJ.pin(m,pi)[0][k] for k in src['package']},'wrong exact current chapter source role')
        asof=RI.metadata(m,rec[pi][1])['request']['chapter_context']['world_reference']['catalog_as_of'];need(src['as_of_sha256']==asof['answer_sha256'],'stale exact chapter canon context')
        other=asof
    J={j['id']:j for j in jobs['jobs']};X={j['job']:j for j in pack['items']}
    need(J and set(J)==set(X) and len(J)==len(jobs['jobs'])==len(pack['items']),'incomplete/duplicate exact returned candidate roster')
    units=[]
    for j in sorted(J):
        x=X[j];z=J[j];pin=x['raw'];i=pin['id']
        need(x['subject']==z['subject'] and x['role']==z['role'] and x['state']==z['state'] and pin['kind']==DD.RAW_KIND and i in rec and i in m._upstream(ci) and pin==PC.pin(rec[i][1]) and x['measurement']['sha256']==pin['sha256'],'foreign candidate raw role/hash/selected lineage')
        units.append(dict(job=j,role=z['role'],subject=z['subject'],state=z['state'],raw=pin,canvas=x['measurement']['canvas'],
                          source_spans=z.get('source_spans',[]),component=z.get('component')))
    need(len({u['raw']['id'] for u in units})==len(units),'candidate raw alias across different roles')
    return dict(pack_id=ci,jobs_id=ji,sheet_id=sheet,rig_id=rig,pack=pack,jobs=jobs,units=units,other=other,noncode=data)

def check_packet(m,rec,x,mode,packet):
    pins=[PC.pin(rec[j][1]) for j in x['noncode']]
    obs=GO.submission_shape(packet,pins,mode);ci,ji=x['pack_id'],x['jobs_id'];need(obs['pack']==PC.pin(rec[ci][1]) and obs['job_set']==PC.pin(rec[ji][1]),'foreign exact observed pack/jobset')
    if mode==GO.C2:
        wanted={(z['subject']['canonical_entity'],z['state']) for z in x['units']}
        need(wanted=={(obs['canonical_entity'],obs['state'])},'generated observation may not omit/alias actor or costume-state roles')
        original=x['other'] if 'intent' in x['other'] else None
        by={z['role']:z for z in x['units']}
        for role,landmarks in packet['supplemental_landmarks'].items():
            w,h=by[role]['canvas'];need(all(DA.point(point,w,h) for point in landmarks.values()),'supplemental measurement outside exact returned candidate canvas')
        recipe=DA.recipe(obs,x['pack'],x['jobs'],x['other'] if original is None else {},original=original)
        return dict(holds=recipe['holds'],metadata_recipe_sha256=W.sha(W.canon(recipe)))
    S,K,D=x['other'];pins=dict(jobs=PC.pin(rec[ji][1]),pack=PC.pin(rec[ci][1]),sheet=PC.pin(rec[x['sheet_id']][1]),skeleton=PC.pin(rec[x['rig_id']][1]))
    recipe=CC.recipe(x['jobs'],x['pack'],obs,S,K,D,pins)
    return dict(holds=[],metadata_recipe_sha256=W.sha(W.canon(recipe)))

def request(m,project_path,project_sha,i,phase):
    from studio import typed_actor_requests as TA
    need(phase in ('packet','observation'),'explicit packet or observed-review phase required')
    p,raw,P,mode,st,e,required=target(m,project_path,project_sha,i);rec,s,g=current_scope(m,required,e);x=roles(m,rec,s,mode)
    pack=rec[x['pack_id']][1];kind,machine_gate,rv,rule,review_gate,review_rule=OBS[mode]
    need(PL.POLICY['gates'][DR.PACK_KIND]=={'design-candidate-pack':DR.PACK_FORMAT,GO.GATE:GO.RULES} and PL.POLICY['human'][GO.GATE]=='reviewer' and PL.POLICY['gates'][kind]=={machine_gate:rv,review_gate:review_rule} and PL.POLICY['human'][review_gate]=='reviewer','current generated review policy differs')
    v=machine(m,pack,'design-candidate-pack',DR.PACK_FORMAT,'DCP-01',GS.CSR.design_candidate_pack_gate)
    if phase=='packet':
        # The pack's own measurement-intake signature is precisely what is
        # owed; do NOT require that future gate before preparing its request.
        deps=sorted((set(s+g)-{pack['id']})|{r['id'] for r in dependency_refs(pack)})
        need(not m.problems(deps,PL.POLICY),'upstream source/returned-candidate proof not currently accepted')
        artifact=pack;gate,version=GO.GATE,GO.RULES
        packet_info=None
    else:
        a=RI.current(m,i,kind);need(set(PC.selected(a))==set(s) and set(PC.guarded(a))==set(g) and LN.proven(m,i,st) and a['note'].endswith('key '+LN.key_of(st,a)),'current measured observation does not match exact producer/selected source')
        need(not m.problems(s+g,PL.POLICY),'current exact independently signed packet/source lineage remains held')
        fn=GS.CSR.design_observation_gate if mode==GO.C2 else GS.CSR.component_observation_gate
        v=machine(m,a,machine_gate,rv,rule,fn)
        bare,packet,bind,_=GO.signed_packet(m,rec,s,mode,output_id=i);d=RI.metadata(m,a)
        need(d=={**bare,'measurement_intake':bind},'actual measured observation differs from currently signed candidate packet')
        validation=TA.check(m,rec,s,packet,i) if TA.shared(s,mode) else check_packet(m,rec,x,mode,packet)
        packet_info=dict(observation=d,packet=packet,validated_metadata=validation)
        artifact=a;gate,version=review_gate,review_rule
    need(p.read_bytes()==raw and m.source_ok() and Manifest(m.path,m.project,trust=m.trust).d==m.d,'source/project/current manifest changed during independent request')
    requirements=(
        {'format':GO.INPUT,'mode':mode,'top_level_fields':['format','mode','inputs','observation','supplemental_landmarks'],
         'required_per_role':{u['role']:(['ankle','heel','toe'] if u['role'].startswith('foot:') else ['left_eye','right_eye','mouth_center'] if u['role'].startswith('expression:') else []) for u in x['units']} if mode==GO.C2 else {},
         'observation_format':DA.OBS if mode==GO.C2 else CC.OBS,'instructions':'Supply actual independently observed measurements and source roles, not guessed values or generated approvals; ordinary source/pixel verification follows.'}
        if phase=='packet' else {'submission_fields':['note'],'instructions':'Independently review the actual measured output and exact source packet. State concrete review observations; do not mark missing evidence approved.'})
    if phase=='observation' and mode==GO.C3:
        body = [u['job'] for u in x['units'] if u['role'].startswith('component-body:')]
        if body:
            requirements['pose_review'] = dict(
                submission_fields=['note','pose_calibrations'],jobs=body,
                row_fields=['job','raw','role','geometry','view_local','source_xy','canvas','independent_method'],
                instructions='Independently measure each listed body component in order. Include its local camera direction, three source points and measurement method. A note alone leaves pose work on hold.')
    if TA.shared(s,mode):
        actors=TA.requirements(x['jobs'])
        need(i in {row['output_id'] for row in actors},'unknown shared measurement output')
        if phase=='packet':
            requirements=dict(format=TA.FORMAT,ordered_actors=actors,
                              entry_fields=['output_id','packet'],packet_requirements=requirements)
        else:
            requirements['rejection'] = dict(verdict='FAIL',submission_fields=['verdict','note'],
                instructions='Describe the defect in this observation. Confirm rejection only. A rejection blocks the actor and grants no retry authority.')
    return dict(format=RULES,authority='UNSIGNED_MANUAL_INDEPENDENT_MEASUREMENT_OR_REVIEW_ONLY',phase=phase,mode=mode,project=m.project,project_sha256=project_sha,
        artifact=PC.pin(artifact),future_observation=i,stage_sha256=SG.digest(st),source_event=m.d['source']['event'],source_scope_sha256=SG.digest(m.source_scope()),
        selected=[PC.pin(rec[j][1]) for j in s],guards=[PC.pin(rec[j][1]) for j in g],technical_evidence_sha256=SG.digest(v),gate=gate,rule_version=version,
        units=x['units'],packet_info=packet_info,submission_requirements=requirements,provider_invoked=False,art_approved=False,release_authorized=False)

def _observation_evidence(req,submission):
    """One current observation. A negative decision is limited to shared C2."""
    need(req['phase']=='observation' and type(submission) is dict
         and (set(submission)=={'note'} or set(submission)=={'note','pose_calibrations'} or
              (set(submission)=={'verdict','note'} and submission['verdict']=='FAIL')),
         'exact observation note or explicit independent rejection required')
    observation = req['packet_info']['observation']
    if 'pose_calibrations' in submission:
        kind,_,_,_,gate,rule = OBS[GO.C3]
        need(req['mode']==GO.C3 and req['artifact']['kind']==kind
             and req['future_observation']==req['artifact']['id']
             and (req['gate'],req['rule_version'])==(gate,rule)
             and type(submission['pose_calibrations']) is list and submission['pose_calibrations'],
             'calibration requires the current independent component observation review')
        return 'PASS',GO.observation_review_evidence(observation,submission['note'],
            pose_calibrations=submission['pose_calibrations'],units=req['units'])
    rows = GO.observation_review_evidence(observation,submission['note'])
    if 'verdict' not in submission:
        return 'PASS',rows
    from manifest import finding_id
    from studio import typed_cast_retake_inputs as retakes
    selected = {p['id']:p for p in req['selected']}
    need(req['mode']==GO.C2 and req['artifact']['kind']==DA.OBS_KIND
         and req['future_observation']==req['artifact']['id']
         and (req['gate'],req['rule_version'])==(retakes.R.GATE,retakes.R.RULE)
         and len(selected)==len(req['selected']) and retakes.TD.JOB in selected
         and selected[retakes.TD.JOB]['kind']==DD.JOB_KIND and retakes.TR.PACK in selected
         and selected[retakes.TR.PACK]['kind']==DR.PACK_KIND
         and W.canon(selected[retakes.TR.PACK])==W.canon(observation['pack']),
         'rejection requires one exact shared C2 observation and intake')
    row, = rows
    row['verdict'] = 'FAIL'
    row['finding'] = finding_id(row)
    retakes._failed_evidence(observation,rows)
    return 'FAIL',rows


def decision_for(req,submission):
    need(req['phase']=='observation' or (req['phase']=='packet' and type(submission) is dict
         and 'verdict' not in submission),'rejection is not a measurement submission')
    reject = req['phase']=='observation' and _observation_evidence(req,submission)[0]=='FAIL'
    result = dict(approved=not reject,request_sha256=SG.digest(req),submission_sha256=SG.digest(submission),
                  artifact=copy.deepcopy(req['artifact']),gate=req['gate'])
    if reject:
        result['rejected'] = True
    return result


def decision_template(req,submission):
    result = decision_for(req,submission)
    result['approved'] = False
    if 'rejected' in result:
        result['rejected'] = False
    return result


def _check_decision(req,expected,submission,decision):
    need(W.canon(req)==W.canon(expected) and W.canon(decision)==W.canon(decision_for(req,submission)),
         'stale/foreign or missing exact independent reviewer decision')


def submit(m,project_path,project_sha,i,phase,expected,submission,decision,reviewer):
    need(isinstance(reviewer,SG.Signer),'explicit existing enrolled independent reviewer signer required')
    req=request(m,project_path,project_sha,i,phase);_check_decision(req,expected,submission,decision)
    p,raw,P,mode,st,e,required=target(m,project_path,project_sha,i);rec,s,g=current_scope(m,required,e);x=roles(m,rec,s,mode)
    from studio import typed_actor_requests as TA
    who=dict(by=reviewer.principal,key_id=reviewer.id);DI.independent_generated(m,who,rec,s,x['jobs_id'],sheet_id=x['sheet_id'])
    if phase=='packet':
        validated=TA.bundle(m,rec,s,submission) if TA.shared(s,mode) else check_packet(m,rec,x,mode,submission)
        verdict,ev='PASS',GO.evidence(submission)
    else:
        if TA.shared(s,mode):TA.independent(m,rec,who)
        validated=req['packet_info']['validated_metadata']
        verdict,ev=_observation_evidence(req,submission)
        need(verdict=='PASS' or TA.shared(s,mode),'only shared C2 rejection is supported')
    a=m.d['artifacts'][req['artifact']['id']];snap=copy.deepcopy(m.d)
    with m._tx():
        need(W.canon(m.d)==W.canon(snap) and p.read_bytes()==raw and m.source_ok(),'current exact project/manifest/source changed before independent signature')
        if phase=='observation' and TA.shared(s,mode):
            from studio import typed_cast_retake_inputs as retakes
            retakes.require_clear(m,i)
        m._record(a['id'],req['gate'],verdict,ev,req['rule_version'],'manual-native-independent-design-review',reviewer)
        if verdict=='FAIL':
            v=m.verdict(i,req['gate'],req['rule_version'])
            need(retakes._pending(m,i) and W.canon(v['evidence'])==W.canon(ev),
                 'current signed independent rejection required')
            retakes._failed_evidence(req['packet_info']['observation'],v['evidence'])
        else:
            v=signed(m,a,req['gate'],req['rule_version'],'reviewer')
        DI.independent_generated(m,v,rec,s,x['jobs_id'],sheet_id=x['sheet_id'])
        if phase=='packet':
            observed=GO.signed_packet(m,rec,s,mode,output_id=i)[1]
            expected=TA.packet(m,rec,s,submission,i) if TA.shared(s,mode) else submission
            need(observed==expected and v['evidence']==GO.evidence(submission),'current signed measurement packet refused')
        else:
            if TA.shared(s,mode):TA.independent(m,rec,v)
            if verdict=='PASS':
                params = dict(units=req['units']) if 'pose_calibrations' in submission else {}
                GO.reviewed_observation(req['packet_info']['observation'],v,**params)
    if verdict=='FAIL':
        return dict(format=RULES,status='HELD',verdict='FAIL',phase=phase,artifact=PC.pin(a),event=v['event'],
                    provider_invoked=False,provider_authorized=False,execution_authorized=False,
                    art_approved=False,release_authorized=False)
    return dict(format=RULES,status='SIGNED_INDEPENDENT_MEASUREMENT_OR_REVIEW_RECORDED_NATIVE_PIXEL_AND_GATE_REPLAY_REQUIRED',phase=phase,artifact=PC.pin(a),event=v['event'],
                validated_metadata=validated,provider_invoked=False,art_approved=False,release_authorized=False)

def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='action',required=True)
    for act in ('request','decision-template','submit'):
        q=sub.add_parser(act);q.add_argument('--phase',choices=('packet','observation'),required=True)
        for k in ('project','project-sha256','manifest','manifest-sha256','artifact','media-authorization','media-authorization-sha256'):q.add_argument('--'+k,required=True)
        q.add_argument('--tools');q.add_argument('--tools-sha256')
        if act!='request':
            for k in ('request','request-sha256','submission','submission-sha256'):q.add_argument('--'+k,required=True)
            if act=='submit':
                for k in ('decision','decision-sha256','reviewer-principal','reviewer-key'):q.add_argument('--'+k,required=True)
    n=p.parse_args(argv)
    try:
        pf,raw=LA.pinned(n.project,n.project_sha256);mp,mraw=LA.pinned(n.manifest,n.manifest_sha256);P,_,out=RUN.load(pf,mp.parent,expected_project_sha=n.project_sha256);need(mp==Path(out)/'manifest.json','ordinary manifest required')
        m=Manifest(mp,P['name'],trust=SG.PINNED);need(mp.read_bytes()==mraw,'manifest pin changed')
        doc=W.exact_json(LA.pinned(n.media_authorization,n.media_authorization_sha256,pf.parent)[1],'exact owner design media scope');need((n.tools is None)==(n.tools_sha256 is None),'exact optional tool pin pair required')
        tools=W.exact_json(LA.pinned(n.tools,n.tools_sha256,pf.parent)[1],'current tools') if n.tools else None
        stages=[s for s in P['stages'] if any(o['id']==n.artifact for o in s.get('makes',[]))];need(len(stages)==1,'exact observation producer required');st=stages[0];mode=RUN.coordinator_mode(st);need(mode in GO.MODES,'native generated observation only')
        with MA.scope(doc,raw,tools,RUN.coordinator_mode,RUN.MEDIA_MODES,pf),MA.stage_scope(m,P,mode,st['makes'][0]):
            if n.action=='request':r=request(m,pf,n.project_sha256,n.artifact,n.phase)
            else:
                req=W.exact_json(LA.pinned(n.request,n.request_sha256,pf.parent)[1],'exact independent review request');submission=W.exact_json(LA.pinned(n.submission,n.submission_sha256,pf.parent)[1],'actual independent reviewer submission')
                if n.action=='decision-template':
                    need(W.canon(req)==W.canon(request(m,pf,n.project_sha256,n.artifact,n.phase)),'stale exact independent request')
                    r=decision_template(req,submission)
                else:
                    d=W.exact_json(LA.pinned(n.decision,n.decision_sha256,pf.parent)[1],'explicit independent reviewer decision')
                    r=submit(m,pf,n.project_sha256,n.artifact,n.phase,req,submission,d,SG.Signer(n.reviewer_key,n.reviewer_principal))
        print(json.dumps(r,indent=1));return 0
    except (Exception,SystemExit) as e:print(json.dumps(dict(status='BLOCKED',reason=str(e)[:350],provider_invoked=False,release_authorized=False)),file=sys.stderr);return 3
if __name__=='__main__':raise SystemExit(main())
