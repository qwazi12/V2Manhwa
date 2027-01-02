"""Whole-cast continuation for existing typed component provider declarations.

No stage is executed. The live continuation still requires the exact private
run and the ordinary issuer, receipt, executor, journal and review checks.
"""
from copy import deepcopy
from pathlib import Path

from finish import art_execution as AE
from studio import typed_component_transport as TCT, provider_attestation as PA
from studio import provider_readiness_stage as RD, art_executor_runtime as RT
from studio import provider_terminal_stage as PT, provider_settlement_stage as PBS

TA,TD,PC,PS,need = TCT.TA,TCT.TD,TCT.PC,TCT.PS,TCT.need
TR,PP,PF = TA.TR,TD.PP,TD.PF
KINDS = (*PA.KINDS,*PP.KINDS,PF.KIND,*RD.KINDS,AE.KIND,RT.KIND,*PT.KINDS,*PBS.KINDS)


def _groups(req,scope):
    """Three contract roles span all requests. Others belong to one actor."""
    names = tuple(TCT.ROLE+who for who in sorted(scope['cast']))
    need(names and names==tuple(sorted(k for k in req if k.startswith(TCT.ROLE))),
         'component provider request cast differs from profile')
    groups = {kind:[] for kind in KINDS}
    for name in names:
        def role(stem):
            return name.replace('-provider-request','-'+stem,1)
        keys = [*('component-tool-'+k for k in PA.KINDS),role('budget'),role('ledger'),
                role('preflight'),*RD.roles(name),role('authorization'),role('started'),
                *PT.roles(name),*PBS.roles(name)]
        for kind,key in zip(KINDS,keys,strict=True):
            r = req[key]
            need(r.kinds==((kind,1),) and r.department==TD.DEPT and r.many and r.workers,
                 'wrong component evidence contract '+key)
            if kind in PA.KINDS:
                need(r.per_request==PA.request_roles(key,req)==names,
                     'observations require all current actor requests')
            groups[kind].append((name,key))
    return names,groups


def context(scope,req,graph,mapped):
    """Extend TD.context only for fault checks. Never persist a singleton alias."""
    if TD.ROLE not in req or not any(k.startswith(TCT.ROLE) for k in mapped):
        return mapped
    names,groups = _groups(req,scope)
    keys = {key for pairs in groups.values() for _,key in pairs}
    need(keys.isdisjoint(mapped),'component evidence may not replace canonical bindings')
    current = {}
    for sid,st in graph[0].items():
        for o in st.get('makes',()):
            role,kind = o.get('request_role',''),o['kind']
            if kind not in groups or not isinstance(role,str) or not role.startswith(TCT.ROLE):
                continue
            tag = role,kind
            need(role in names and tag not in current and sid==o['id'] and sid in scope['auxiliary']
                 and len(st['makes'])==1 and not st.get('diagnostic')
                 and type(st.get('retries')) is int and st['retries']==0,
                 'hidden, repeated, draft or retryable component evidence')
            current[tag] = sid
    if not current:
        return mapped
    need(all(len(mapped.get(name,[]))==1 for name in names),
         'one complete request per actor required before component evidence')
    result = dict(mapped)
    for kind,pairs in groups.items():
        if not current:
            break
        for name,key in pairs:
            sid = current.pop((name,kind),None)
            need(sid is not None,'missing component evidence for '+name+' at '+kind)
            if kind in PA.KINDS:
                q = PA.proposal(graph[0][mapped[name][0]],kind)
                need(q['id']==sid,'renamed actor observation')
            result.setdefault(key,[]).append(sid)
    need(not current,'unmapped component evidence')
    return result


def _validate(req,bound,graph,home,scope):
    from studio import typed_provider_partitions as V
    return V.validate(req,bound,graph,home,scope)


def _validate_all(req,bound,graph,home,scope):
    """Replay the existing full graph checks, including declaration guards."""
    for check in (PS.request_faults,PS.attestation_faults,PP.faults,PF.faults):
        for _,why in check(req,bound,graph,home):
            raise PC.ContractError(why)
    for worker in (RD,AE,RT,PT,PBS):
        for _,why in worker.faults(req,bound,graph,home,scope=scope):
            raise PC.ContractError(why)


def _pending(groups,bound):
    for kind,pairs in groups.items():
        if any(key not in bound for _,key in pairs):
            need(all(key not in bound for _,key in pairs),'partial component evidence')
            return kind,pairs
    return None,()


def _batch(project,scope,req,bound,graph,home,kind,pairs,manifest):
    """Use the same planners and issuance checks as the ordinary provider desk."""
    keys = list(dict.fromkeys(k for _,k in pairs))
    def item(key):
        return dict(role=key,department=TD.DEPT,blocker=PS.HOLDS[kind][0],
                    status='EXACT_DECLARATION_HELD',proposal=None,execution_authorized=False,
                    media_authorized=False,provider_authorized=False,production_release=False)
    rows = [item(k) for k in keys]
    if kind in (*PA.KINDS,*PP.KINDS,PF.KIND):
        planner = (PS._attestations if kind in PA.KINDS else
                   PS._positions if kind in PP.KINDS else PF.enrich_item)
        for row in rows:
            planner(row,project,dict(scope,bindings=bound),req,graph,home,manifest)
    else:
        worker = (RD if kind in RD.KINDS else AE if kind==AE.KIND else RT if kind==RT.KIND
                  else PT if kind in PT.KINDS else PBS)
        rows = worker.enrich(project,scope,req,bound,graph,home,rows,manifest=manifest)
    batch = []
    need([r['role'] for r in rows]==keys,'incomplete or foreign actor declarations')
    for row in rows:
        need(row['status']=='DECLARATION_SET_READY_NOT_APPROVED' and not row.get('blocker')
             and row.get('proposals') and all(row[k] is False for k in (
                 'execution_authorized','media_authorized','provider_authorized','production_release')),
             'current independent evidence required for '+kind)
        for q in row['proposals']:
            name,key = pairs[len(batch)]
            need(row['role']==key and q['params']['request_role']==name,
                 'component declaration escaped its current actor')
            batch.append(q)
    need(len(batch)==len(pairs)==len({q['id'] for q in batch}),
         'one distinct declaration per actor required')
    return batch


def hold_rows(scope,req,bound,rows):
    """A generic metadata offer cannot replace the approved actor continuation.

    Apply this after the provider enrichers so a partial offer for one actor
    never leaves the private batch as a separately composable canonical role.
    """
    if TD.ROLE not in req or not any(k.startswith(TCT.ROLE) for k in bound):
        return rows
    names,groups = _groups(req,scope)
    managed = {*names,*(k for pairs in groups.values() for _,k in pairs)}
    result = []
    pending = [name for name in names if name not in bound]
    for row in rows:
        role = row['role']
        if role not in managed:
            result.append(row)
        elif role not in bound:
            rule = req[role]
            parents = rule.direct+rule.any_direct+rule.per_request+rule.any_ancestors+rule.guard_direct
            missing = list(dict.fromkeys([*pending,*(k for k in parents if k not in bound)]))
            detail = PS.HOLDS[rule.kinds[0][0]][1]
            result.append(dict(role=role,department=TD.DEPT,auxiliary=True,missing=missing,
                status='EXACT_DECLARATION_HELD',proposal=None,blocker='SIGNED_ACTOR_CONTINUATION_REQUIRED',
                detail=detail+' Continue through the checked actor run.',
                execution_authorized=False,media_authorized=False,
                provider_authorized=False,production_release=False))
    return result


def _current(m,project,graph,bound,names,groups,stages,grant):
    """Require the exact run's selected inputs, guard pins and approved receipts."""
    from manifest import Manifest
    from studio import typed_layout_discovery as D
    by,out,_,anc,_,_ = graph
    targets = [bound[name][0] for name in names]
    seen = set(targets)
    for pairs in groups.values():
        if not all(k in bound for _,k in pairs):
            break
        ids = [sid for k in dict.fromkeys(k for _,k in pairs) for sid in bound[k]]
        need(len(ids)==len(names)==len(set(ids)) and seen.isdisjoint(ids),
             'actor evidence reused across request groups')
        seen.update(ids)
        targets.extend(ids)
    ancestry = seen.union(*(anc[s] for s in seen))
    D._roster(graph,ancestry,stages,grant)
    need(Manifest(m.path,project=m.project,trust=m.trust).d==m.d and m.source_ok()
         and all(out[i][0]['id']==i and not TA.RUN.media_stage(by[i]) for i in targets),
         'changed component source or unregistered evidence')
    pins,_,_ = D._records_for(graph,ancestry,targets,m.d['artifacts'],m.d['source'])
    TA.CEL.approved(None,m,targets)
    need(not D.LN.unproven(m,targets,project['stages']), 'unproven component provider evidence')
    for name in names:
        rid, = bound[name]
        auth = name.replace('-provider-request','-authorization',1)
        if auth not in bound:
            TCT.PRQ.verified(m,project,rid)
            continue
        # A durable start consumes the old ledger position. Never try to
        # create a new approval from a historical authorization.
        from studio import art_terminal_verifier as ATV
        aid, = bound[auth]
        a = TA.RI.metadata(m,m.d['artifacts'][aid])
        rec,job = ATV.auth_current(m,a,aid)
        ji = by[rid]['inputs'][0]
        units = TA.RI.metadata(m,m.d['artifacts'][ji])['jobs']
        need(TA.CEL.pin(rec)==pins[aid] and TA.CEL.pin(job)==pins[ji]==a['job_set']
             and a['jobs']==[j['id'] for j in units]
             and a['provider_request_sha256']==pins[rid]['sha256'],
             'different component job set, approval or actor')
        settlement = PBS.roles(name)[-1]
        if settlement in bound:
            PBS.verified(m,project,bound[settlement][0])


def _next(project,home,scope,plan,*,live=None,limit=1):
    if plan['requests']:
        return plan
    need(plan['project']==project and scope==TA.runtime_scope(project,home)
         and type(limit) is int and 1<=limit<=len(KINDS),
         'current source and actor scope required')
    profile = {k:scope[k] for k in TA.CSR.CO.PROFILE_FIELDS}
    req = PC.requirements(source_mode='typed-text',cast=scope['cast'],rates=scope['rates'],**profile)
    names,groups = _groups(req,scope)
    actors = deepcopy(plan['actor_stages'])
    requests = []
    def inspect(document,current):
        graph = TR._graph(document,home)
        checks,bound = TD.context(document,current,req,graph,home)
        need(all(bound.get(name)==actors[name] for name in names),
             'incomplete or swapped current component request list')
        _validate(checks,bound,graph,home,current)
        return graph,checks,bound

    graph,checks,bound = inspect(project,scope)
    manifest = None
    if live is not None:
        from studio import signer as SG
        manifest,stages,grant = live
        need(manifest is not None and limit==1,'only one step per signed run')
        stamp = SG.stamp(manifest.trust)
        _current(manifest,project,graph,bound,names,groups,stages,grant)
    for _ in range(limit):
        kind,pairs = _pending(groups,bound)
        if not kind:
            break
        batch = _batch(project,scope,checks,bound,graph,home,kind,pairs,manifest)
        doc = TR._extend(project,home,batch)
        ids = [q['id'] for q in batch]
        need(all(not TA.RUN.media_stage(s) and s['makes'][0]['kind']==kind
                 for s in doc['stages'][len(project['stages']):]),
             'unexpected media or component evidence worker')
        if live is not None:
            _current(manifest,project,graph,bound,names,groups,stages,grant)
            need(stamp==SG.stamp(manifest.trust) and scope==TA.runtime_scope(project,home),
                 'changed approved source, trust or actor list')
        scope = dict(scope,project_sha256=PC.digest(doc),auxiliary=scope['auxiliary']+ids)
        project = doc
        graph,checks,bound = inspect(project,scope)
        need(all(sid in bound[key] for sid,(_,key) in zip(ids,pairs)),
             'missing or exchanged component evidence after composition')
        requests.extend(batch)
    for pairs in groups.values():
        for _,key in pairs:
            if key in bound:
                actors[key] = list(bound[key])
    return dict(plan,project=project,requests=requests,actor_stages=actors,holds=[
        'Approved actor-specific evidence, independent checks and a fresh signed run are required. '
        'Start, delivery, charge and settlement must match the same durable attempt.'])


def continuation(project,home,scope,jobs,pack,pins,recipes,*,limit=1):
    """Unsigned metadata projection only. No published facts or receipts."""
    home = Path(home).resolve()
    plan = TCT.continuation(project,home,scope,jobs,pack,pins,recipes)
    return _next(project,home,scope,plan,limit=limit)


def checked(m,project,home,scope,stages,grant):
    """The only live route. No successor can authorize the next declaration."""
    home = Path(home).resolve()
    plan = TCT.checked(m,project,home,scope,stages,grant)
    return _next(project,home,scope,plan,live=(m,stages,grant))
