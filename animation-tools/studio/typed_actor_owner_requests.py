"""Read-only owner decision roster for the first original cast.

The owner still answers each individual gate. A roster is neither that
answer nor an art-spending scope, provider request or execution grant.
"""
from studio import independent_reviewer as IR, typed_component_inputs as CI
from studio import typed_return_requests as TR

TD,SD,OA,PC,need = CI.TD,CI.SD,CI.OA,CI.PC,CI.need
DD,AD = TD.DD,TD.DD.AD


def held_run(project,code,result,blocked):
    """The runner reports both blocked and failed stages under exit code one."""
    release = result['release']
    # LIN-01 also reports the absent outputs of blocked downstream stages.
    # They stay blocked. No error on a registered artifact can be dismissed.
    waiting = {b['stage'] for b in blocked}
    absent = {o['id'] for s in project['stages'] if s['id'] in waiting
              for o in s.get('makes',()) if o['id'] not in result['files']}
    return (code==1 and bool(blocked) and all(b['state']=='BLOCKED' for b in blocked)
            and result['unlinked']==[] and result.get('released') is None
            and release['source_authorised'] is True and release['blocked'] is True
            and all(p.get('gate')=='LIN-01' and p.get('artifact') in absent
                    for p in release['problems'] if p.get('code')=='LINEAGE FAIL'))


def _targets(project,home):
    """Only the exact singleton plan alongside its distinct source-first job."""
    by = {s['id']:s for s in project['stages']}
    need(len(by)==len(project['stages']) and TR.applies(project)
         and project['render_mode']=='ordinary-prop' and PC.rates_of(project)==[24,48,60]
         and TD._home(by)==home,'expected the prepared original design graph')
    TD._chain(by)
    _,plan = CI.planned(by)
    request, = [s for s in by.values() if any(o['kind']==TD.PRQ.KIND and o.get('role')==TD.ROLE
                                              for o in s.get('makes',()))]
    need(TD.verify_declaration(project,request),'missing shared design provider declaration')
    return {sid:by[sid]['makes'][0]['id'] for sid in (TD.SI.MODE,plan,TD.JOB)}


def _group(m,action,ids,missing):
    """Never trim a group. A foreign obligation needs a separate complete planner."""
    if action==IR.DESIGN:
        kind,gate,rule = OA.KIND,OA.OWNER_GATE,OA.OWNER_RULE
    else:
        need(action==IR.START and ids==[TD.JOB],'only the actual shared job may request dispatch')
        kind,gate,rule = DD.JOB_KIND,AD.AUTH_GATE,AD.AUTH_RULES
    return _summary(m,action,ids,missing,kind,gate,rule)


def _summary(m,action,ids,missing,kind,gate,rule):
    need(len(set(ids))==len(ids) and len(set(missing))==len(missing)
         and missing and set(missing)<=set(ids),'missing or duplicated actor decisions')
    request = IR.owner_request(m,action)
    items = request['items']
    need([r['artifact']['id'] for r in items]==sorted(ids)
         and all(r['artifact']['kind']==kind and r['gate']==gate and r['rule_version']==rule
                 and r['role']=='owner' for r in items)
         and request['provider_authorized'] is request['release'] is False,
         'unexpected or incomplete owner decision group')
    return dict(status='OWNER_DECISION_REQUIRED',action=action,item_count=len(items),
                pending_count=len(missing),request_sha256=IR.SG.digest(request),
                individual_gate_replay_required=True,approved=False,provider_authorized=False,
                execution_authorized=False,release_authorized=False)


def _current(m,graph,rows,targets):
    """Check the actual selected and guarded closure before reporting any item."""
    from studio import design_independent_review_work_order as review
    from studio import typed_layout_discovery as discovery
    by,out,_,anc,_,_ = graph
    sids = set(targets).union(*(anc[s] for s in targets))
    ids = list(targets.values())
    need(all(rows[s]['draft'] is False and rows[s]['makes']==[o['id'] for o in out[s]]
             and rows[s]['state'] in (('REGISTERED',) if 'files' in by[s] else ('RAN','CURRENT'))
             and not ('run' in by[s] and TR.RUN.media_stage(by[s])) for s in sids),
         'incomplete current metadata producers')
    records = m.d['artifacts']
    _,products,index = discovery._records_for(graph,sids,ids,records,m.d['source'])
    from studio import implementation_tables as IT
    table_stages = IT.scope(list(by.values()))
    for i in products:
        st = by[index[i][0]]
        p = m.file(i)
        need(p==p.resolve(strict=True) and p.is_file() and p.stat().st_nlink==1
             and discovery.LN.proven(m,i,st,implementation=st['id'] in table_stages),'unproven original actor dependency')
    policy = TR.RUN.PL.POLICY
    need(not m.unwitnessed(ids,policy,TR.RUN.gateset.witness(m)),
         'missing current upstream machine witnesses')
    missing = []
    docs = {}
    for sid,i in targets.items():
        if sid==TD.JOB:
            gate,version,rule,fn = DD.GATE,DD.RULES,'DAJ-01',review.GS.CSR.design_art_gate
            owner = AD.AUTH_GATE
        else:
            gate,version,rule,fn = 'original-intent-data',OA.RULES,'ODI-01',review.GS.CSR.original_design_intent_gate
            owner = OA.OWNER_GATE
        a = records[i]
        measured = review.machine(m,a,gate,version,rule,fn)['evidence']
        need(review.GS.witness_rows(m,i,a['version'],a['fp'],gate,version)==measured
             and measured[0]['missing_units']==[] and rows[sid]['gates'][i][gate]=='PASS',
             'missing independent current technical evidence')
        if m.verdict(i,owner) is None:
            missing.append((i,owner))
        elif sid!=TD.JOB:
            need(OA.authorized(m,i),'existing creative authority could not be verified')
        docs[sid] = PC.strict(SD.DJ.pin(m,i)[1])
    problems = m.problems(ids,policy)
    need(all(p['code'] in ('NO VERDICT','STALE VERDICT') for p in problems)
         and sorted((p['artifact'],p['gate']) for p in problems)==sorted(missing),
         'unresolved upstream decisions or invalid existing owner evidence')
    return docs,[i for i,_ in missing]


def pending(m,project,home,stages):
    """Only for the current blocked data runner. No packet, paths or identities leave here."""
    from manifest import Manifest
    need(type(m) is Manifest and not m._held and m.project==project['name']==m.d['project']
         and m.path==m.root/'manifest.json'==m.path.resolve(strict=True)
         and m.trust==IR.SG.PINNED.resolve() and m.source_ok(),'signed original project required')
    stamp = IR.SG.stamp(m.trust)
    rows = {r['stage']:r for r in stages}
    need(len(rows)==len(stages) and list(rows)==[s['id'] for s in project['stages']]
         and all(r['state'] in ('BLOCKED','CURRENT','REGISTERED','RAN') for r in stages)
         and any(r['state']=='BLOCKED' for r in stages),'incomplete or failed run')
    targets = _targets(project,home)
    job = targets.pop(TD.JOB)
    available = {s:i for s,i in targets.items() if i in m.d['artifacts']}
    need(set(available)=={s for s in targets if rows[s]['state'] in ('CURRENT','RAN')},
         'registered and replayed creative producers differ')
    if not available:
        return None
    graph = TR._graph(project,home)
    docs,missing = _current(m,graph,rows,available)
    if TD.SI.MODE in docs:
        source = PC.strict(SD.DJ.pin(m,TD.SAS.SOURCE)[1])
        need(source['authority']==SD.SINGLE and source['source_event']==m.d['source']['event'],
             'expected one current source scene')
    for sid,doc in docs.items():
        need(doc['format']==(OA.SCENE_FORMAT if sid==TD.SI.MODE else OA.FORMAT),
             'wrong original creative intent producer')
    if len(docs)==2:
        local,plan = docs.values()
        need(local['source_record']['id']!=plan['source_record']['id']
             and PC.canon(local['subjects'])==PC.canon(plan['subjects'])
             and local['source']==plan['source'],'inconsistent original design inputs')
    if missing:
        result = _group(m,IR.DESIGN,list(available.values()),missing)
    else:
        if available!=targets or job not in m.d['artifacts'] or m.verdict(job,AD.AUTH_GATE) is not None:
            return None
        TD.require_source_cast(m,project)
        jobs,missing = _current(m,graph,rows,{TD.JOB:job})
        doc = jobs[TD.JOB]
        TD.subject(project,doc,[j['id'] for j in doc['jobs']])
        result = _group(m,IR.START,[job],missing)
    need(Manifest(m.path,m.project,trust=IR.SG.PINNED).d==m.d and m.source_ok()
         and stamp==IR.SG.stamp(m.trust),'changed owner decision scope')
    return result


def _component_group(m,project,cast,requests,documents,pins,missing):
    """The settled original job remains in START. Only C3 jobs may be pending."""
    from studio import typed_component_transport as transport
    need(cast and set(cast)==set(TD._cast(project)) and len(cast)==len(set(cast))
         and [q['params']['role'] for q in requests]==[transport.ROLE+w for w in cast],
         'complete ordered original component roster required')
    ids = [q['inputs'][0] for q in requests]
    need(set(documents)==set(ids) and TD.JOB not in ids and set(missing)<=set(ids)
         and pins[TD.JOB]==IR.SEM.pin(m.d['artifacts'][TD.JOB]),
         'wrong pending component or original job')
    seen = set()
    for q,i in zip(requests,ids):
        doc = documents[i]
        units = [row['id'] for row in doc['jobs']]
        transport.complete(q['params']['role'],project,doc,units,q['inputs'],pins)
        need(seen.isdisjoint(units) and pins[i]==IR.SEM.pin(m.d['artifacts'][i]),
             'changed component pin or shared job between actors')
        seen.update(units)
    return _summary(m,IR.START,[TD.JOB,*ids],missing,DD.JOB_KIND,AD.AUTH_GATE,AD.AUTH_RULES)


def pending_components(m,project,home,scope,stages,grant):
    """Offer only the current complete C3 decision, inside the signed actor runner."""
    from manifest import Manifest
    from studio import design_independent_review_work_order as review, typed_layout_discovery as D
    from studio import typed_component_transport as transport
    TC = transport.TC
    by = {s['id']:s for s in project['stages']}
    candidates = [o['id'] for s in by.values() if any(i.startswith('src-'+TC.PREFIX)
                  for i in s.get('needs',())) for o in s.get('makes',())
                  if o['kind']==DD.JOB_KIND and o['id']!=TD.JOB]
    if not candidates:
        return None
    need(type(m) is Manifest and not m._held and m.project==project['name']==m.d['project']
         and m.path==m.root/'manifest.json'==m.path.resolve(strict=True)
         and m.trust==IR.SG.PINNED.resolve() and m.source_ok(),'signed original project required')
    records = m.d['artifacts']
    missing = [i for i in candidates if i in records and m.verdict(i,AD.AUTH_GATE) is None]
    if not missing:
        return None
    stamp = IR.SG.stamp(m.trust)
    need(len(by)==len(stages)==len(project['stages']) and [r['stage'] for r in stages]==list(by)
         and all(r['state'] in ('REGISTERED','CURRENT','RAN') for r in stages)
         and project['render_mode']=='ordinary-prop' and PC.rates_of(project)==[24,48,60]
         and TD._home(by)==home and CI.planned(by) and scope==TC.TA.runtime_scope(project,home),
         'complete current original actor run required')
    plan = TC.checked(m,project,home,scope,stages,grant)
    source = PC.strict(SD.DJ.pin(m,TD.SAS.SOURCE)[1])
    need(source['authority']==SD.SINGLE and source['source_event']==m.d['source']['event'],
         'expected one current original scene')
    # _next constructs declarations in memory. Never persist or expose them.
    requests = transport._next(project,home,scope,plan)['requests']
    cast = scope['cast']
    jobs = [TC.CB._one(plan['actor_stages'][TC.BATCH+w]) for w in cast]
    need(len(jobs)==len(set(jobs))==len(candidates) and set(jobs)==set(candidates)
         and [q['inputs'][0] for q in requests]==jobs,'partial or pre-dispatched component roster')
    graph = TR._graph(project,home)
    _,out,_,anc,_,_ = graph
    targets = set(jobs)|{TC.CB._one(scope['bindings'][t]) for t in TD.TOOLS}
    outputs = [TC.CB._one(out[s])['id'] for s in targets]
    ancestry = targets.union(*(anc[s] for s in targets))
    D._roster(graph,ancestry,stages,grant)
    pins,_,_ = D._records_for(graph,ancestry,outputs,records,m.d['source'])
    rows = {r['stage']:r for r in stages}
    docs = {}
    for i in jobs:
        a = records[i]
        evidence = review.machine(m,a,DD.GATE,DD.RULES,'DAJ-01',review.GS.CSR.design_art_gate)['evidence']
        need(review.GS.witness_rows(m,i,a['version'],a['fp'],DD.GATE,DD.RULES)==evidence
             and evidence[0]['missing_units']==[] and rows[i]['gates'][i][DD.GATE]=='PASS',
             'current measured component job witness required')
        # Rebuild the actual complete candidate roster from selected current C2 inputs.
        doc = DD.make(review.GS.Ctx(PC.ROOT,project,m.file(i),m=m,id=i))
        if i not in missing:
            issues,facts = DD.standing(m,i,PC.ROOT,project,[j['id'] for j in doc['jobs']])
            need(not issues and facts['job_set']==pins[i] and facts['jobs']==doc['jobs']
                 and facts['source']['event']==m.d['source']['event'],'incomplete prior component decision')
        docs[i] = doc
    result = _component_group(m,project,cast,requests,docs,pins,missing)
    policy = TR.RUN.PL.POLICY
    problems = m.problems(outputs,policy)
    need(all(p['code']=='NO VERDICT' and p['gate']==AD.AUTH_GATE for p in problems)
         and sorted(p['artifact'] for p in problems)==sorted(missing)
         and not m.unwitnessed(outputs,policy,TR.RUN.gateset.witness(m))
         and not D.LN.unproven(m,outputs,project['stages'])
         and Manifest(m.path,m.project,trust=IR.SG.PINNED).d==m.d and m.source_ok()
         and stamp==IR.SG.stamp(m.trust),'unverified or changed component decision scope')
    return result
