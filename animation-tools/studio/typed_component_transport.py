"""Route source-first C3 jobs to the ordinary per-actor request worker.

The temporary role map is only for provider validation. A declaration gives
no permission to start, reserve, pay, sign, publish, or adopt anything.
"""
from copy import deepcopy
from pathlib import Path

from studio import typed_component_requests as TC, provider_stage_requests as PS

TA, TD, PC, need = TC.TA, TC.TD, TC.PC, TC.need
PRQ, DD = TD.PRQ, TD.DD
ROLE = 'component-provider-request@'


def _job(project,who,st):
    """Anchor the existing C3 declaration to this actor's original signed root."""
    from studio import typed_component_inputs as TCI
    TCI.references({s['id']:s for s in project['stages']},st)
    actor = TD._cast(project)[who]
    sid,ids = st['id'],st['inputs']
    root = 'src-'+TC._label(actor)
    worker,dept,outputs = TA.DG.declaration('design-art-jobs',sid,dict(output_id=sid,scoped=True))
    need(len(ids)>7 and st['needs'][3:7]==[root,TC.SAS.SOURCE,TD.STORY,TC.SI.MODE]
         and sid=='char-'+PC.digest([TC.BATCH+who,actor['order_sha256'],dict(scoped=True),ids])[:32]
         and st==dict(id=sid,department=dept,needs=st['needs'],inputs=ids,guard_inputs=[],
                      run=['{py}',worker,'design-art-jobs'],makes=outputs,retries=0),
         'substituted source-first component job, actor or intent')


def context(project,scope,req,graph,home,mapped):
    """Recover auxiliary jobs and requests only for TD.context's provider checks."""
    by,out,_,_,selected,guards = graph
    if TD.ROLE not in req or not any(k.startswith(ROLE) for k in req):
        return mapped
    need(not any(k.startswith((TC.BATCH,ROLE)) for k in mapped),
         'typed components may not replace singleton roles')
    bound = dict(mapped)
    actors = TD._cast(project)
    roots = {'src-'+TC._label(a):who for who,a in actors.items()}
    jobs = set()
    for sid,st in by.items():
        if not any(o['kind']==DD.JOB_KIND for o in out[sid]):
            continue
        sources = roots.keys() & set(st.get('needs',()))
        if not sources and not any(v['kind']=='character-sheet' for _,v in selected[sid].values()):
            continue
        root, = sources
        who = roots[root]
        _job(project,who,st)
        need(sid in scope['auxiliary'] and TC.BATCH+who not in bound
             and bound.get(TC.ROLE+who)==[root] and not guards[sid]
             and list(selected[sid])==[out[n][0]['id'] for n in st['needs']],
             'repeated component job or changed source bindings')
        bound[TC.BATCH+who] = [sid]
        jobs.add(sid)
    if jobs:
        TC.verify_scope(project,scope,home,by,out,req)
        need(len(jobs)==len(actors),'incomplete component job roster')
    for sid,st in by.items():
        for o in st.get('makes',()):
            if o['kind']!=PRQ.KIND:
                continue
            role = o.get('role','')
            if not role.startswith(ROLE):
                need(not jobs.intersection(st.get('needs',())), 'relabeled component request')
                continue
            need(role in req and role not in bound and sid in scope['auxiliary']
                 and PRQ.profile(role).job in bound, 'foreign or repeated component request')
            q = PRQ.proposal(role,req,bound,graph)
            proofs = sorted(out[TC.CB._one(bound[t])][0]['id'] for t in TD.TOOLS)
            need(sid==q['id'] and st==dict(id=sid,department=TD.DEPT,needs=q['needs'],
                 inputs=q['inputs'],guard_inputs=proofs,run=['{py}',PRQ.WORKER,PRQ.MODE],
                 makes=[PRQ.declaration(**q['params'])],retries=0)
                 and PRQ.validate_binding(role,st,req,bound,graph,home),
                 'changed component request, tools or proof guards')
            bound[role] = [sid]
    return bound


def complete(role,project,doc,jobs,selected,pins):
    """After the ordinary request checks, require every approved C3 job, once."""
    who = role.removeprefix(ROLE)
    need(role==ROLE+who and who in TD._cast(project),'foreign typed component role')
    actor = TD._cast(project)[who]
    by = {s['id']:s for s in project['stages']}
    st = by[selected[0]]
    _job(project,who,st)
    ids = st['inputs']
    from studio import typed_component_inputs as TCI
    basis = doc['component_basis']
    home = TD._home(by)
    parents = [st['id'],*st['needs'],*(TD.PTI.ROOTS[t] for t in TD.TOOLS)]
    need(len(selected)==len(parents)==len(set(selected)), 'wrong selected component request count')
    for sid,i in zip(parents,selected):
        output, = PC.source_outputs(by[sid],home,TA.RUN.PL.POLICY,PC.ROOT)
        pin = TC.SP.pin_shape(pins[i],output['kind'])
        need(i==output['id']==pin['id'] and (not output.get('source') or output['hash']==pin['sha256']),
             'foreign or changed component input or tool')
    need(selected[1:-len(TD.TOOLS)]==ids and pins[st['id']]['sha256']==PC.sha(TA.W.canon(doc)+b'\n')
         and [pins[i]['kind'] for i in selected[-len(TD.TOOLS):]]==list(PRQ.TOOLS)
         and doc['authority']==TC.CJ.AUTHORITY
         and jobs==[j['id'] for j in doc['jobs']]==sorted(set(jobs)) and jobs
         and TC.SP.exact_pin(pins,basis['sheet'])==ids[0]
         and TC.SP.exact_pin(pins,basis['skeleton'])==ids[1]
         and TC.SP.exact_pin(pins,basis['candidate_recipe'])==TC.SP.exact_pin(pins,doc['work_order'])==ids[2]
         and TC.SP.exact_pin(pins,doc['intent'])==ids[3]
         and TC.SP.exact_pin(pins,basis['source_record'])==TC.SAS.SOURCE
         and PC.canon(basis['original_intent'])==PC.canon(TA.A.auth(pins[TC.SI.MODE]))
         and [TC.SP.exact_pin(pins,p) for p in doc['references']]==sorted(TCI.references(by,st))
         and actor['subject']['canonical_entity']==TA.OA.entity(pins[ids[5]]['sha256'],who),
         'incomplete actor approval or substituted component job parents')
    PRQ._subject(role,project,doc,jobs)
    TC.CB._jobs(doc,actor['subject'],True,actor['canonical_job'],basis['state'])


def _next(project,home,scope,plan):
    """One exact batch per actor. Never split, replace, or reorder a batch."""
    need(plan['project']==project and not plan['requests']
         and scope==TA.runtime_scope(project,home), 'current typed component roster required')
    graph = TC.TR._graph(project,home)
    by,out,_,_,selected,_ = graph
    profile = {k:scope[k] for k in TA.CSR.CO.PROFILE_FIELDS}
    req = PC.requirements(source_mode='typed-text',cast=scope['cast'],rates=scope['rates'],**profile)
    TD.PTI.verify(project,scope,by,out,home,req)
    checks,bound = TD.context(project,scope,req,graph,home)
    need(TD.ROLE in bound and all(t in bound and t+'-input' in bound for t in TD.TOOLS)
         and not list(PS.tool_faults(checks,bound,by,out,selected,home))
         and not list(PS.request_faults(checks,bound,graph,home)),
         'current shared design and four exact tools and proof guards required')
    actors = deepcopy(plan['actor_stages'])
    batch = []
    for who in scope['cast']:
        role,job = ROLE+who,TC.BATCH+who
        need(bound.get(job)==actors[job], 'component job differs from current actor and source')
        q = PRQ.proposal(role,checks,bound,graph)
        actors[role] = [q['id']]
        if role in bound:
            need(bound[role]==actors[role], 'changed component request stage')
        else:
            batch.append(q)
    doc = TC.TR._extend(project,home,batch) if batch else deepcopy(project)
    final = TC.TR._graph(doc,home)
    updated = dict(scope,auxiliary=scope['auxiliary']+[q['id'] for q in batch],
                   project_sha256=PC.digest(doc))
    req,check = TD.context(doc,updated,req,final,home)
    need(all(check.get(ROLE+w)==actors[ROLE+w] for w in scope['cast'])
         and not list(PS.request_faults(req,check,final,home)),
         'missing or invalid component request after composition')
    return dict(plan,project=doc,requests=batch,actor_stages=actors,holds=[
        'Each actor needs a current signed decision covering the whole C3 job set, '
        'four verified tools, independent provider checks and approved returns before adoption.'])


def continuation(project,home,scope,jobs,pack,pins,recipes):
    """Inert projection only. It cannot publish a request or verify a signature."""
    home = Path(home).resolve()
    plan = TC.continuation(project,home,scope,jobs,pack,pins,recipes)
    return plan if plan['requests'] else _next(project,home,scope,plan)


def checked(m,project,home,scope,stages,grant):
    """Recheck C2 and the current C3 approval before proposing any request."""
    from manifest import Manifest
    from studio import typed_layout_discovery as D, gateset as GS, signer as SG
    home = Path(home).resolve()
    plan = TC.checked(m,project,home,scope,stages,grant)
    if plan['requests']:
        return plan
    result = _next(project,home,scope,plan)
    graph = TC.TR._graph(project,home)
    by,out,_,anc,_,_ = graph
    roles = result['actor_stages']
    jobs = {w:TC.CB._one(roles[TC.BATCH+w]) for w in scope['cast']}
    proofs = {t:TC.CB._one(scope['bindings'][t]) for t in TD.TOOLS}
    requests = {w:TC.CB._one(roles[ROLE+w]) for w in scope['cast']}
    proposed = {q['id']:q for q in result['requests']}
    targets = set(jobs.values())|set(proofs.values())|(set(requests.values())-proposed.keys())
    ancestry = targets.union(*(anc[s] for s in targets))
    outputs = [out[s][0]['id'] for s in targets]
    D._roster(graph,ancestry,stages,grant)
    stamp = SG.stamp(m.trust)
    records = m.d['artifacts']
    pins,_,_ = D._records_for(graph,ancestry,outputs,records,m.d['source'])

    def replay():
        need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d and SG.stamp(m.trust)==stamp
             and m.source_ok() and not D.LN.unproven(m,outputs,project['stages']),
             'changed source, trust or missing provider receipt')
        TD.require_source_cast(m,project)
        TA.CEL.approved(None,m,outputs)
        for t,s in proofs.items():
            root, = out[TC.CB._one(scope['bindings'][t+'-input'])]
            PS._signed_pin(m,project,scope,graph,root)
            a = records[root['id']]
            PRQ.V._witness(a,GS.witness_rows(m,a['id'],a['version'],a['fp'],
                                            'source-record',PRQ.V.PDR.RULES))
            i = out[s][0]['id']
            p = pins[i]
            row, = GS.witness_rows(m,i,p['version'],p['fp'],PRQ.V.GATE,PRQ.V.RULES) or []
            need(row['rule']=='PTV-01' and row['verdict']=='PASS' and row['units']==[i]
                 and row['evidence']['kind']=='measured' and not row.get('missing_units'),
                 'missing measured current tool validation')
        decisions = {}
        for who,i in jobs.items():
            sid = requests[who]
            selected = (proposed[sid] if sid in proposed else by[sid])['inputs']
            doc = TA.RI.metadata(m,records[i])
            units = [j['id'] for j in doc['jobs']]
            issues,facts = DD.standing(m,i,PC.ROOT,project,units)
            need(not issues and facts['job_set']==pins[i] and facts['jobs']==doc['jobs']
                 and facts['source']['event']==m.d['source']['event'], 'wrong approved actor batch')
            if proposed:
                # Before appending any declaration, replay every decision at
                # the current journal position, even on a partial resume.
                body = (PRQ.I.verified(m,project,i,selected) if sid in proposed
                        else PRQ.verified(m,project,sid))
                need(body['job_set']==pins[i] and body['jobs']==units,
                     'incomplete or stale actor request decision')
                decisions[who] = PC.digest(body)
            else:
                # A completed declaration graph is not a new pre-reservation
                # decision. Verify the registered worker's measured replay.
                p = pins[sid]
                for gate,rv,rule in (('source-record',PRQ.PSR.RULES,'PRS-01'),(PRQ.GATE,PRQ.RULES,'PRQ-01')):
                    row, = GS.witness_rows(m,sid,p['version'],p['fp'],gate,rv) or []
                    need(row['rule']==rule and row['verdict']=='PASS' and row['evidence']['kind']=='measured'
                         and not row.get('missing_units'), 'current component request witness required')
            complete(ROLE+who,project,doc,units,selected,pins)
        return decisions

    first = replay()
    need(first==replay() and scope==TA.runtime_scope(project,home)
         and Manifest(m.path,project=m.project,trust=m.trust).d==m.d and stamp==SG.stamp(m.trust),
         'changed source, signed actor decision or request inputs')
    return result
