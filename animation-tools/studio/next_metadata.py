"""Propose exact next closed metadata departments from a partial scoped project.

No source approval, signing, media, worker launch, or invented assets. This
front door derives declarations only for fixed simple typed modes with all
required direct roles already bound; dynamic frame/art jobs need actual work
orders. Each proposal must be independently re-pinned before execution.
"""
from pathlib import Path
from studio import production_contract as PC,department_graph as DG,policy as PL,run as RUN
ROOT=Path(__file__).resolve().parents[1]
RULES='next-studio-metadata-1'
FIXED={'environment-light-authoring-request','source-reaction-scope','adaptive-geometry-claims-generated','reader-work-orders','series-research-continuity','normalize-source','normalize-reading','compile-plan','series-research','approved-adaptive-constraints','approved-adaptive-layout','adaptive-geometry-review','approved-native-stage','approved-native-motion','approved-native-camera','source-continuity-requirements','approved-source-continuity','approved-continuity-authoring','approved-continuity-compile','approved-air-roster','approved-air-spec','approved-actor-state-plan','approved-world-compile','approved-wind-source','approved-wind-contract','approved-wind-pin','approved-wind-field','air-model-calibration-request','air-model-calibration','world-source-evidence-adopt','approved-world-directives','source-continuity','continuity-authoring','continuity-compile','native-guide-numerical-record','approved-render-request','native-background-requests','native-environment-surface-package','mouth-source-requirements'}
def need(ok,why):
    if not ok:raise ValueError(why)

def prepared_scope(project_raw, work, home):
    """Map only the original factory's exact source roles. No approval is implied."""
    project = PC.strict(project_raw)
    graph = PC.project_structure(project,PL.POLICY,ROOT,home)
    return _prepared_scope(project_raw,project,work,home,graph)


def _prepared_scope(project_raw,project,work,home,graph):
    """Within one validated graph read. No persisted graph or caller role map."""
    from studio import character_stage_requests as CSR
    from collections import Counter
    need(work['source_mode']=='typed-text' and project['character_order_scope']==CSR.bind(work),
         'prepared character scope mismatch')
    by, out, _, _, selected, guards = graph
    profile = work['profile']
    cast = sorted(work['actors'])
    roles = PC.requirements(source_mode='typed-text',cast=cast,rates=work['rates'],**profile)
    bindings = {}
    roots = {'original-design-choices':'src-scene-design-choices',
             'source':'src-story', 'reader-first':'src-reader-first', 'reader-second':'src-reader-second',
             'reader-review':'src-reading-review', 'reader-attestations':'src-reader-attestations',
             'reader-roster':'src-reader-roster', 'reader-register':'src-reader-register',
             'department-work-profile':'src-department-profile'}
    for key, sid in roots.items():
        if key not in roles or sid not in by:
            continue
        need(roles[key].mode in ('source','supplied') and not by[sid].get('diagnostic')
             and len(out[sid])==1 and out[sid][0].get('source') and out[sid][0]['kind']=='data'
             and PC.hash_ok(out[sid][0]['hash']), 'foreign or draft source role '+key)
        bindings[key]=[sid]
    need('source' in bindings,'missing original typed story stage')
    for key, sid in [('source-normalized','source-normalization'),('reader-work-orders','reader-work-orders'),
                     ('reading-comparison','reading-normalization')]:
        if sid not in by or key not in roles or by[sid].get('diagnostic'):
            continue
        rule=roles[key]
        # A raw register in a planning graph is not a native commit/reveal ceremony.
        if any(k not in bindings for k in rule.direct):
            continue
        expected={o['id'] for k in rule.direct for stage in bindings[k] for o in out[stage]}
        mode=PC.expected_coordinator(key,source_mode='typed-text',**profile)
        need(not guards[sid] and set(selected[sid])==expected and by[sid]['run'][1] in rule.workers
             and RUN.coordinator_mode(by[sid])==mode
             and Counter(o['kind'] for o in out[sid])==Counter(dict(rule.kinds)),
             'foreign reader or source role '+key)
        bindings[key]=[sid]
    if 'reader-commitment-set' in roles:
        from studio import reader_stage_requests as RS
        bindings.update(RS.prepared_bindings(project,home))
    from studio import department_stage_bindings as DB
    preview = DB.prepared_bindings(by,out,work['rates'],home)
    need(preview.keys() <= roles.keys(), 'foreign preview profile')
    bindings.update(preview)
    from studio import design_work_inputs as DWI
    bindings.update(DWI.bindings(by,out,home))
    from studio import typed_component_requests as TC
    bindings.update(TC.bindings(project,by,out,home,roles))
    from studio import typed_audio_intent as TAI
    bindings.update(TAI.bindings(project,by,out,home,profile))
    from studio import provider_tool_inputs as PTI
    bindings.update(PTI.bindings(project,by,out,home,roles))
    from studio import typed_preview_requests as TPV
    bindings.update(TPV.bindings(project,by,out,home,roles))
    from studio import typed_scene_discovery as TSD
    bindings.update(TSD.model_bindings(project,home,by,out,roles))
    # A signed continuation can already contain automatically issued tool
    # validations. Restore their exact bindings without inferring any approval.
    from studio import provider_stage_requests as PS
    for sid,st in by.items():
        if not any(o['kind']==PTI.V.KIND for o in out[sid]):
            continue
        proof, = st['makes']
        key=proof['role']
        need(key in roles and key in PTI.V.ROLES and key not in bindings
             and key+'-input' in bindings and not guards[sid],
             'unbound, duplicate or guarded provider validation')
        q=PS._proof(key,bindings[key+'-input'],out)
        need(sid==q['id'] and st['makes']==PTI.V.dg_declaration(q['mode'],sid,q['params'])[2]
             and st['needs']==q['needs'] and list(selected[sid])==q['inputs']
             and PTI.V.validate_inputs(st,by,selected[sid],home),
             'changed original provider validation during resume')
        bindings[key]=[sid]
    assigned={s for row in bindings.values() for s in row}
    scope=dict(format=PC.FORMAT,project=project['name'],project_sha256=PC.sha(project_raw),
               source_mode='typed-text',source_sha256=out['src-story'][0]['hash'],cast=cast,
               rates=work['rates'],bindings=bindings,auxiliary=[i for i in by if i not in assigned],**profile)
    raw=PC.canon(scope)
    return PC.scope_data(raw,PC.sha(raw),project_raw,project)

def propose(project_raw,scope_raw,scope_sha,home,*,manifest=None):
    p=PC.strict(project_raw);s=PC.scope_data(scope_raw,scope_sha,project_raw,p)
    home=Path(home).resolve();graph=PC.project_structure(p,PL.POLICY,ROOT,home)
    by,out,edges,anc,_,_=graph
    from studio import typed_audio_intent as TAI
    TAI.verify_scope(p,s,home,by,out)
    ctx=(s['source_mode'],s['audio_mode'],s['cast'],s['rates'],s.get('sound_mode','procedural'),s.get('character_mode','supplied'),s.get('render_mode','bloodshot'))
    req=PC.requirements(*ctx,environment_mode=s.get('environment_mode'));bound=s['bindings'];seen=set()
    from studio import typed_scene_discovery as TSD
    TSD.verify_model(p,s,home,by,out,req)
    if 'local_plans' in s:
        from studio import typed_plan_bindings as TP
        seen.update(TP.verify_scope(p,s,home,graph,manifest=manifest))
    from studio import provider_tool_inputs as PTI
    PTI.verify(p,s,by,out,home,req)
    from studio import typed_preview_requests as TPV
    TPV.verify(p,s,by,out,home,req)
    from studio import typed_component_requests as TC
    TC.verify_scope(p,s,home,by,out,req)
    need(set(bound)<=set(req),'unknown canonical role binding')
    for role,ids in bound.items():
        need(isinstance(ids,list) and ids and (req[role].many or len(ids)==1) and not seen.intersection(ids) and all(i in by for i in ids),'duplicate or foreign role/stage binding')
        seen.update(ids)
        for i in ids:
            from collections import Counter
            need(Counter(x['kind'] for x in out[i])==Counter(dict(req[role].kinds)),'bound role output kind mismatch '+role)
    need(set(s['auxiliary']).isdisjoint(seen) and set(s['auxiliary'])<=set(by),'foreign auxiliary stage')
    need(set(by)==seen|set(s['auxiliary']),'unmapped current stage must not enter automatic composition')
    src=[o for i in bound.get('source',[]) for o in out[i]]
    need(len(src)==1 and src[0].get('source') and src[0]['kind']=='data' and src[0]['hash']==s['source_sha256'],'exact declared raw source pin required')
    q=Path(src[0]['path']);declared=Path(by[bound['source'][0]]['files'][0]);declared=declared if declared.is_absolute() else ROOT/declared
    need(q.is_file() and (q.is_relative_to(home) or q.is_relative_to(ROOT)) and declared.absolute()==q and not declared.is_symlink(),'raw source must be an exact local declared regular file')
    need(PC.sha(q.read_bytes())==s['source_sha256'],'current source bytes differ')
    if 'character_order_scope' in p:
        from studio import department_stage_bindings as DB
        exact_preview = DB.prepared_bindings(by,out,s['rates'],home)
        if exact_preview:
            need({k:v for k,v in bound.items() if k.startswith('preview-request@')}==exact_preview,
                 'missing or swapped preview role binding')
    native_reader='character_order_scope' in p and 'reader-commitment-set' in req
    if native_reader:
        from studio import reader_stage_requests as RS, reader_commit_reveal as CR
        exact=RS.prepared_bindings(p,home)
        protected={*CR.MODES,*RS.GROUPS.values(),'reading-comparison'}
        need({k:v for k,v in bound.items() if k in protected}==exact,
             'changed current reader protocol scope')
    rows=[]
    for role,r in req.items():
        if role in bound or r.optional:continue
        mode=PC.expected_coordinator(role,ctx[4],ctx[1],ctx[5],ctx[0],ctx[6],s.get('environment_mode'))
        row=dict(role=role,department=r.department,missing=[],status='',proposal=None)
        if native_reader and role in protected:
            row.update(status='SOURCE_OR_REVIEW_REQUIRED',detail='Current independent reader evidence required')
        elif r.mode in ('source','supplied'):
            row['status']='SOURCE_OR_REVIEW_REQUIRED'
        elif r.many or r.rate is not None or mode not in FIXED:
            row['status']='EXACT_WORK_ORDER_OR_MANUAL_SCOPE_REQUIRED'
        else:
            directs=[x for x in r.direct if not req[x].optional or x in bound]
            guards=[x for x in r.guard_direct if not req[x].optional or x in bound]
            miss=[x for x in directs+guards if x not in bound]
            if miss:row.update(status='WAIT_DEPENDENCIES',missing=miss)
            elif r.any_direct or r.any_ancestors:row['status']='EXACT_ALTERNATIVE_SOURCE_ROSTER_REQUIRED'
            else:
                ds=list(dict.fromkeys(i for k in directs for i in bound[k]));gs=list(dict.fromkeys(i for k in guards for i in bound[k]))
                need(not set(ds)&set(gs),'selected role cannot also be guard')
                deps=ds+gs;up=set(deps)|set().union(*(anc[i] for i in deps))
                missed=[k for k in r.ancestors if not req[k].optional and (k not in bound or not set(bound[k])<=up)]
                if missed:row.update(status='WAIT_EXACT_ANCESTRY',missing=missed)
                else:
                    # Never silently choose among siblings or dynamic scope.
                    sid='auto-'+role
                    inputs=[o['id'] for i in ds for o in out[i]]
                    proposal=dict(id=sid,mode=mode,needs=deps,inputs=inputs,params={'output_id':sid})
                    try:
                        ext=DG.extend(p,[proposal],home,render_mode=ctx[6])
                        st=ext['project']['stages'][-1];need(not RUN.media_stage(st),'actual media stage cannot be automatically proposed')
                        need(st['department']==r.department,'worker department differs from canonical role')
                        from collections import Counter
                        need(Counter(o['kind'] for o in st['makes'])==Counter(dict(r.kinds)),'actual coordinator output kind differs')
                        row.update(status='DECLARATION_READY_NOT_APPROVED',proposal=proposal)
                    except (ValueError,KeyError,TypeError,OSError,RUN.Invalid) as e:row.update(status='EXACT_DECLARATION_HELD',detail=str(e)[:180])
        rows.append(row)
    from studio import character_stage_requests as CSR
    rows=CSR.enrich(p,s,home,rows,manifest=manifest)
    from studio import typed_stage_requests as TS
    rows=TS.enrich(p,s,home,rows,req,manifest=manifest)
    from studio import design_work_inputs as DWI
    DWI.verify(p,s,home,by,out,manifest=manifest)
    from studio import provider_stage_requests as PS
    rows=PS.enrich(p,s,req,graph,rows,manifest=manifest,home=home)
    return dict(format=RULES,project_sha256=PC.sha(project_raw),scope_sha256=scope_sha,roles=rows,authority='DECLARATION_ONLY_REPIN_AND_USE_CURRENT_RUNNER_GATES',media_authorized=False,execution_authorized=False,release_authorized=False)

def compose_ready(project_raw,scope_raw,scope_sha,home,*,limit=32,manifest=None):
    """Compose the declaration closure of all currently bound metadata roles.
    No supplied role is synthesized, no provider is called, and a subsequent
    independently pinned project/scope is mandatory. Runtime gates still own
    every transitively selected input; composition is not approval or execution.
    """
    need(type(limit) is int and 1<=limit<=128,'finite declaration expansion limit required')
    project=PC.strict(project_raw);scope=PC.scope_data(scope_raw,scope_sha,project_raw,project)
    prior_project,prior_scope=PC.sha(project_raw),scope_sha
    # Returned objects have a canonical byte encoding even if the pinned
    # originals used indentation or another valid serialization. Validate
    # exact originals first, then independently re-pin the successor pair.
    project_raw=PC.canon(project);scope['project_sha256']=PC.sha(project_raw)
    scope_raw=PC.canon(scope);scope_sha=PC.sha(scope_raw)
    added=[]
    ready_status={'DECLARATION_READY_NOT_APPROVED','DECLARATION_SET_READY_NOT_APPROVED'}
    for _ in range(limit):
        report=propose(project_raw,scope_raw,scope_sha,home,manifest=manifest)
        ready=next((r for r in report['roles'] if r['status'] in ready_status),None)
        if ready is None:break
        role=ready['role']
        batch=ready['proposals'] if ready['status']=='DECLARATION_SET_READY_NOT_APPROVED' else [ready['proposal']]
        ids=[q['id'] for q in batch]
        need(ids and role not in scope['bindings'] and len(ids)==len(set(ids)) and
             set(ids).isdisjoint(s['id'] for s in project['stages']),'unexpected role or stage collision')
        successor=DG.extend(project,batch,home,render_mode=scope.get('render_mode','bloodshot'))['project']
        appended=successor['stages'][len(project['stages']):]
        need([st['id'] for st in appended]==ids and all(not RUN.media_stage(st) for st in appended),
             'incomplete or private stage group cannot enter metadata composition')
        project=successor
        if ready.get('auxiliary'):
            scope['auxiliary'].extend(ids)
        else:
            scope['bindings'][role]=ids
        project_raw=PC.canon(project);scope['project_sha256']=PC.sha(project_raw)
        scope_raw=PC.canon(scope);scope_sha=PC.sha(scope_raw)
        added.extend(dict(role=role,stage=q['id'],mode=q['mode']) for q in batch)
        # A live manifest authorizes only the exact incoming graph. Fresh
        # witnesses are required before any later batch can use the successor.
        if manifest is not None:break
    remaining=propose(project_raw,scope_raw,scope_sha,home,manifest=None if added else manifest)['roles']
    return dict(format='metadata-declaration-closure-1',prior_project_sha256=prior_project,prior_scope_sha256=prior_scope,project=project,scope=scope,project_sha256=PC.sha(project_raw),scope_sha256=scope_sha,added=added,remaining=remaining,limit_reached=len({x['role'] for x in added})==limit and any(x['status'] in ready_status for x in remaining),authority='DECLARATION_ONLY_REPIN_AND_USE_CURRENT_RUNNER_GATES',media_authorized=False,execution_authorized=False,release_authorized=False)

def main(argv=None):
    import argparse,json,sys
    a=argparse.ArgumentParser(description=__doc__)
    for k in ('project','project-sha256','scope','scope-sha256'):a.add_argument('--'+k,required=True)
    a.add_argument('--compose-ready',action='store_true');a.add_argument('--limit',type=int,default=32)
    n=a.parse_args(argv)
    try:
        p=Path(n.project).absolute();scope=Path(n.scope).absolute()
        need(p.is_file() and p==p.resolve() and scope.is_file() and scope==scope.resolve() and scope.is_relative_to(p.parent),'exact local project and scope paths required')
        raw=p.read_bytes();need(PC.sha(raw)==n.project_sha256,'exact independent project pin required')
        RUN.load(p,None,n.project_sha256)
        result=compose_ready(raw,scope.read_bytes(),n.scope_sha256,p.parent,limit=n.limit) if n.compose_ready else propose(raw,scope.read_bytes(),n.scope_sha256,p.parent)
        print(json.dumps(result,indent=1));return 0
    except (ValueError,OSError,TypeError,KeyError,RUN.Invalid) as e:
        print(json.dumps(dict(status='BLOCKED',reason=str(e)[:250],execution_authorized=False)),file=sys.stderr);return 3
if __name__=='__main__':raise SystemExit(main())
