"""Static one-scene contract view of the native drawing request and its prefix.

The caller has replayed TD.context and E._validate on the original inventory.
No work order, provider evidence, execution or approval is issued here.
"""
from studio import project_factory as PF, typed_cel_provider as T, typed_evidence_projection as I

C,PC,need = T.C,T.PC,T.need
DS,TP,DB = C.DS,C.TP,C.A.DB


def _orders(project,scope,home,graph):
    """Derive the original drawing order from the same local department roster."""
    from studio import chapter_department_orders as DO, typed_audio_intent as TAI
    source,reading,assembly = TP._original(project,home,graph,scope)
    jobs = DO.SJ.compile(source,reading,assembly)
    join = DO.SC.compile(source,reading,assembly,jobs)
    root, = graph[1][DS.ROOTS['department-work-profile']]
    raw = TAI._read(dict(path=root['path'],sha256=root['hash']),home,'department profile')
    profile = DO.DW.profile(PC.strict(raw),source,reading,join['join_sha256'])
    need(all(profile[k]==scope[k] for k in DO.CHOICES),'changed drawing department profile')
    original, = assembly['scenes']
    roster, = DO.DW.compile(source,reading,None,profile,{},assembly=assembly,
                            jobs=jobs,join=join)['scenes']
    return dict(profile=profile,scenes=[DO._scene(roster,original['plan'],profile)])


def _preview(project,scope,home,graph,rules,jid):
    """Recover just the declarations checked by C.batch and A.selection.

    Follow needs order, not guard_inputs' lexical ordering. Each plan must
    select the original request for the matching rate and pose.
    """
    by,_,_,_,selected,guards = graph
    row, = scope[TP.FIELD]
    guide, = C.A.V.guide_ids(graph,[row])
    roots = C.A.V.sources(project,home,graph,scope)
    ids = [i for i,(_,o) in guards[jid].items() if o['kind']==DB.T.ACCEPT]
    bound = {}
    for role,i in zip(rules[C.JOBS].guard_direct,ids,strict=True):
        need(role.startswith('preview-acceptance@'),'foreign drawing guard role')
        bound[role] = [i]
        for key in rules[role].direct:
            (kind,_), = rules[key].kinds
            producers = [a for a,(s,o) in selected[i].items() if o['kind']==kind and s==a]
            need(producers and key not in bound and (rules[key].many or len(producers)==1),
                 'missing or repeated preview parent')
            bound[key] = producers
            DS._bound_role(key,rules[key],producers,graph,scope)
        DS._bound_role(role,rules[role],[i],graph,scope)
        plan,align,visual = rules[role].direct
        pid, = bound[plan]
        need(not guards[i] and list(selected[i])==by[i]['inputs']
             and all(pid in selected[j] for j in bound[align]+bound[visual]),
             'changed preview declaration or exchanged pose')
    return dict(scene=row['scene'],source_plan_sha256=row['source_plan_sha256'],
                requests=[],bindings=bound,acceptance_guard_ids=ids,
                roots={k:dict(id=i) for k,i in dict(roots,guides=guide).items()})


def project(project,scope,home,graph,rules,audit,checks,mapped):
    """Account for the exact model and job even before any provider request.

    The saved scope must keep these local producers auxiliary. The audit
    still owes all global predecessors, guards and actual approvals.
    """
    by,out,edges,_,selected,guards = graph
    bound = dict(audit['bindings'])
    need({C.ROLE,C.JOBS}.isdisjoint(bound) and {C.ROLE,C.JOBS}.isdisjoint(scope['bindings']),
         'pre-bound typed drawing model or job')
    sources = [sid for sid,st in by.items() if sid==C.ROOT or any(
        a.get('is')=='exact caller-pinned '+C.ROLE for a in st.get('assets',{}).values())]
    has_jobs = any(o['kind']==T.P.JOB_KIND for items in out.values() for o in items)
    if not sources and not has_jobs and T.ROLE not in mapped:
        return audit
    # PC.scope_data has pinned the saved bytes. The native declaration
    # planner uses a separate canonical graph digest, never a source grant.
    digest = PC.digest(project)
    need(scope['project_sha256'] in (digest,PC.sha(PF.canon(project)))
         and list(by.values())==project['stages'],
         'changed drawing project')
    used = TP.validate_shape(scope,project).union(*(set(ids) for ids in bound.values()))
    need(sources==[C.ROOT] and C.ROOT not in used and scope['auxiliary'].count(C.ROOT)==1
         and audit['auxiliary'].count(C.ROOT)==1 and not selected[C.ROOT] and not guards[C.ROOT]
         and rules[C.ROLE]==checks[C.ROLE]==PC.Role(C.ROLE,'drawing',(('data',1),),mode='supplied'),
         'missing, reused or changed painter descriptor')
    model = C.model(graph,home)
    need(model and [model]==C.RUN.stage_artifact_ids(by[C.ROOT],home)
         and sum(o.get('hash')==out[C.ROOT][0]['hash']
                 for rows in out.values() for o in rows if o.get('source'))==1,
         'aliased painter descriptor')
    DS._bound_role(C.ROLE,rules[C.ROLE],[C.ROOT],graph,scope)
    bound[C.ROLE] = [C.ROOT]
    added = {C.ROOT}

    def projected():
        return dict(audit,bindings=bound,auxiliary=[sid for sid in audit['auxiliary'] if sid not in added])
    if not has_jobs and T.ROLE not in mapped:
        return projected()

    jid = T._job(graph,scope)
    need(T.TD.ROLE in bound and selected[jid].get(model)==(C.ROOT,out[C.ROOT][0]),
         'foreign drawing job or painter model')
    groups = {key:kind for kind,((_,key),) in T._groups(checks).items()}
    rid = None
    if T.ROLE in mapped:
        rid, = mapped[T.ROLE]
        need(mapped[C.JOBS]==[jid] and all(bound[k]==mapped[k]==scope['bindings'][k]
                 for tool in T.TOOLS for k in (tool,tool+'-input'))
             and T.PRQ.validate_binding(T.ROLE,by[rid],rules,mapped,graph,home),
             'different drawing job, original tool or guard')
    else:
        need(C.JOBS not in mapped and groups.keys().isdisjoint(mapped),'premature provider job binding')
        mapped = {**mapped,C.JOBS:[jid]}
    orders = _orders(project,scope,home,graph)
    preview = _preview(project,scope,home,graph,rules,jid)
    doc,pending,_ = C.batch(project,home,graph,dict(scope,project_sha256=digest),orders,[preview])
    need(doc==project and not pending,'missing native drawing declaration')

    for key in (C.JOBS,T.ROLE,*groups):
        rule = rules[key]
        need(key not in bound and rule==checks[key] and not rule.optional
             and rule.mode=='production' and rule.department=='drawing',
             'pre-bound or changed drawing contract')
        if key not in mapped:
            continue
        sid, = mapped[key]
        st = by[sid]
        need(sid not in used and sid not in added and audit['auxiliary'].count(sid)==1
             and scope['auxiliary'].count(sid)==1 and type(st.get('retries')) is int
             and st['retries']==0 and len(out[sid])==1 and out[sid][0]['id']==sid
             and list(selected[sid])==st['inputs'] and sorted(guards[sid])==st['guard_inputs']
             and edges[sid]==set(st['needs']),'hidden, reused or changed drawing producer')
        DS._bound_role(key,rule,[sid],graph,scope)
        if key in groups:
            need(rid is not None,'drawing evidence without its own provider request')
            I._check_stage(graph,mapped,{rid},sid,T.ROLE,groups[key])
        bound[key] = [sid]
        added.add(sid)
    return projected()
