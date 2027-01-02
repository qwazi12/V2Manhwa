"""Static inventory for source-first component jobs and guarded requests.

Retain the native obligations, including plan inputs, even where the source
declarations differ. No C2 approvals, C3 returns or tool grants are inferred.
"""
from pathlib import Path

from studio import typed_component_transport as TCT, typed_design_projection as design
from studio import typed_plan_bindings as TP

PC, TD, PRQ = design.PC, design.TD, design.PRQ
TC, TA, need = TCT.TC, TCT.TA, PC.need
TR = TA.TR


def _actors(project,scope,graph,home,*,actor_stages=None,return_groups=None):
    """Rebuild the C2 declarations from original identities and declared raw jobs."""
    by,out,_,_,selected,guards = graph
    source,reading = TP._documents(project,home,graph,scope)
    active = TD.SAS.design_jobs(TD.SAS.source_scope(source,reading,scope['source_sha256']))
    choices = PC.strict(TC.DWI._root(by,out,home,TD.CHOICE))
    cast,authors = TA.A.source_actors(dict(jobs=active),choices)
    work = TA.CSR._current(scope,project['character_order_scope'])
    need(set(cast)==set(work['actors']) and list(selected[TR.PACK])==[TD.JOB,TR.BATCH]
         and not guards[TR.PACK] and not guards[TR.BATCH],
         'wrong source cast or shared candidate pack')
    ids,owners,_ = TR._selection(project,graph)
    TR._start_guard(graph,ids,owners)
    jobs = {a['subject']['canonical_entity']:{} for a in cast.values()}
    descriptions = []
    for i,(sid,o) in selected[TR.BATCH].items():
        if o['kind']!=TD.DD.RAW_KIND:
            continue
        item, = by[sid]['makes']
        d = item['draws']
        entity,role,j = d['actor'],d['part'],d['item']
        need(entity in jobs and role not in jobs[entity] and PC.hash_ok(j)
             and i==sid==TR.raw_id(j) and TD.JOB in selected[sid] and not guards[sid],
             'wrong, duplicate or unrelated original actor view')
        jobs[entity][role] = j
        # Invert only DR.draws' three source fields. Replay all declared
        # return edges and the derived side, never infer a measured job set.
        descriptions.append(dict(id=j,role=role,subject=dict(canonical_entity=entity)))
    need([d['id'] for d in descriptions]==sorted({d['id'] for d in descriptions}),
         'duplicate or reordered shared return jobs')
    groups = TR.return_groups(dict(jobs=descriptions),ids,owners)
    need(TR._next(graph,groups)==(None,[]),'incomplete original return declarations')

    requests,actors,stages = [],{},{}
    for who,order in cast.items():
        subject = order['subject']
        entity = subject['canonical_entity']
        identity = dict(source_entity=who,canonical_entity=entity,actor=subject['asset_actor'],
                        work_job=order['job_id'],state=authors[who]['state'])
        target = dict(identity,output_id='typed-observation-'+PC.digest(identity)[:32],jobs=jobs[entity])
        need(sorted(target['jobs'])==sorted(TC.CB._roles(order['requirements'])),
             'missing or extra initial actor views')
        batch,roles = TA._actor_requests(target,work,out[TD.STORY][0]['id'],by)
        need(stages.keys().isdisjoint(roles),'duplicate C2 roles across original actors')
        stages.update(roles)
        requests.extend(batch)
        views = roles['design-view@'+who]
        # For wordless work the component planner uses all non-expression
        # views and the neutral expression. Ordering by measured byte hash
        # remains a live recipe check, unavailable to a declaration audit.
        refs = {i for i,k in zip(views,sorted(target['jobs']),strict=True)
                if not k.startswith('expression:') or k=='expression:neutral'}
        need('expression:neutral' in target['jobs'],'missing neutral expression')
        parents = [TC.CB._one(roles[k+'@'+who]) for k in ('character-sheet','skeleton','design-recipe')]
        actors[who] = parents,refs
    need(all(q['id'] in by and type(by[q['id']].get('retries')) is int for q in requests),
         'missing or invalid C2 declarations')
    TA._extend(project,home,requests)
    if actor_stages is not None:
        need(not actor_stages,'actor stages must be independently derived')
        actor_stages.update(stages)
    if return_groups is not None:
        need(not return_groups,'shared return groups must be independently derived')
        return_groups.update(groups)
    return actors


def project(project,scope,home,graph,req):
    """Map only exact component job/request pairs, without changing any rule."""
    rules,audit = design.project(project,scope,home,graph,req)
    if audit is scope:
        return rules,audit
    home = Path(home).resolve()
    by,out,_,_,selected,guards = graph
    # TD.context calls TCT.context on the original unprojected scope. It
    # verifies each actor's root, job identity, request and four tool guards.
    _,mapped = TD.context(project,scope,req,graph,home)
    roles = {who:TCT.ROLE+who for who in scope['cast'] if TCT.ROLE+who in mapped}
    if not roles:
        return rules,audit
    bound = dict(audit['bindings'])
    aux = audit['auxiliary']
    need(TD.ROLE in bound and len(roles)==len(scope['cast']),
         'incomplete actor requests or missing shared design request')
    actors = _actors(project,scope,graph,home)
    used = {sid for ids in bound.values() for sid in ids}
    added = set()
    for who,role in roles.items():
        batch = TC.BATCH+who
        job, = mapped[batch]
        sid, = mapped[role]
        need(batch not in bound and role not in bound and not rules[batch].optional
             and not rules[role].optional and job!=sid and all(
                 aux.count(i)==1 and i not in used and i not in added
                 and type(by[i].get('retries')) is int and by[i]['retries']==0 for i in (job,sid)),
             'hidden, repeated or noncanonical component work')
        fixed,refs = actors[who]
        fixed = [*fixed,TC.CB._one(bound[TC.ROLE+who]),TD.SAS.SOURCE,TD.STORY,TD.SI.MODE]
        from studio import typed_component_inputs as TCI
        fixed.extend(TCI.planned(by))
        deps = by[job]['needs']
        need(deps[:len(fixed)]==fixed and len(deps)==len(fixed)+len(refs)
             and set(deps[len(fixed):])==refs and not guards[job]
             and list(selected[job])==[out[i][0]['id'] for i in deps],
             'foreign sheet, rig, recipe, source or reference views')
        bound[batch] = [job]
        proofs = {out[TC.CB._one(bound[k])][0]['id'] for k in TD.TOOLS}
        need(set(guards[sid])==proofs and list(selected[sid])==by[sid]['inputs']
             and PRQ.validate_binding(role,by[sid],rules,bound,graph,home),
             'different actor request or tool proofs')
        bound[role] = [sid]
        added.update((job,sid))
    return rules,dict(audit,bindings=bound,auxiliary=[i for i in aux if i not in added])
