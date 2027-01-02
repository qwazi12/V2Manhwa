"""Validate sequential environment work with the ordinary provider gates.

A request may follow a complete declaration chain. That never proves a
settlement. The signed desk still replays the ledger and all actual returns.
"""
from studio import typed_plate_provider as P

E,need,PC = P.E,P.need,P.PC


def _view(graph,bound,keys,part,omit):
    """Only independent provider chains may be checked at different phases.

    Keep all jobs, tools, proofs and unrelated declarations. Never clip an
    input, guard or ancestor to make a partial graph validate.
    """
    by,_,edges,anc,_,_ = graph
    keep = by.keys()-omit
    need(all(not omit.intersection(edges[s]) and not omit.intersection(anc[s])
             and not omit.intersection(by[s].get('needs',())) for s in keep),
         'another producer already consumes an incomplete environment chain')
    current = {key:ids for key,ids in bound.items() if key not in keys}
    for key in keys:
        ids = bound.get(key,[])[part]
        if ids:
            current[key] = ids
    return current,tuple({s:v for s,v in index.items() if s in keep} for index in graph)


def _checked(req,bound,graph,home,scope):
    """Check the whole inventory first, then apply the existing equal-count checks."""
    by,out,_,_,selected,guards = graph
    if P.ROLE not in bound:
        E._validate_all(req,bound,graph,home,scope)
        return None
    roster,requests,complete = P.prefix(graph)
    count = len(requests)
    need(count and complete in (count-1,count) and bound[P.ROLE]==requests
         and bound.get(P.JOB)==roster[:count] and count<=len(roster),
         'wrong environment job, request order or complete partition count')
    for _,why in E.PS.tool_faults(req,bound,by,out,selected,home):
        raise PC.ContractError(why)
    for _,why in E.PS.request_faults(req,bound,graph,home):
        raise PC.ContractError(why)

    groups = P._groups(req,1)
    keys = [P.ROLE,*(pairs[0][1] for pairs in groups.values())]
    # prefix() has checked actual stage order and kind. Reconcile every
    # occurrence with the supplied role map before constructing either view.
    ids = []
    for sid,stage in by.items():
        for o in stage.get('makes',()):
            if o.get('request_role')!=P.ROLE and o.get('role')!=P.ROLE:
                continue
            need(sid==o['id'] and len(stage['makes'])==len(out[sid])==1
                 and stage['department']=='background' and not stage.get('diagnostic')
                 and type(stage.get('retries')) is int and stage['retries']==0
                 and stage['inputs']==list(selected[sid])
                 and set(stage['guard_inputs'])==set(guards[sid]),
                 'ambiguous or changed environment provider declaration')
            ids.append(sid)
    width = len(keys)
    observed = {k:ids[i::width] for i,k in enumerate(keys) if i<len(ids)}
    need(observed=={k:v for k,v in bound.items() if k in keys}
         and len(ids)==len(set(ids)) and len(ids)//width==complete
         and ids[::width]==requests,'unbound, missing, repeated or stale environment role')
    keys = {*keys,P.JOB}
    claimed = set(ids)|set(roster)
    need(claimed<=set(scope['auxiliary']) and not claimed.intersection(
             s for key,stages in bound.items() if key not in keys for s in stages)
         and claimed.isdisjoint(s for stages in scope['bindings'].values() for s in stages),
         'hidden environment provider work or duplicate role credit')

    if not complete or complete==count:
        E._validate_all(req,bound,graph,home,scope)
        return None if complete==count else (bound,graph)

    # Split by phase, not by kind. Each record must pass its complete
    # ordinary validator with its original job, source and all guard edges.
    previous = set(ids[:complete*width])
    current = set(ids[complete*width:])
    finished,historical = _view(graph,bound,keys,slice(complete),current)
    active,projected = _view(graph,bound,keys,slice(complete,None),previous)
    E._validate_all(req,finished,historical,home,scope)
    E._validate_all(req,active,projected,home,scope)
    return active,projected


def validate(req,bound,graph,home,scope):
    """Fault checks only. No new bindings, evidence or verification credit."""
    _checked(req,bound,graph,home,scope)


def batch(project,scope,req,bound,graph,home,kind,pairs,manifest):
    """Only the next missing evidence for one active request. Never issue it."""
    need(graph==E.TR._graph(project,home),'current exact environment graph required')
    view = _checked(req,bound,graph,home,scope)
    need(view is not None,'no pending environment request')
    active,projected = view
    expected,targets = E._pending(P._groups(req,1),active)
    need(expected is not None and expected==kind and pairs==targets,
         'the next environment evidence must follow the current request')
    # The issued-evidence checks and graph extension always receive the
    # complete original project, scope and manifest, never a replay copy.
    result = E._batch(project,scope,req,active,projected,home,kind,pairs,manifest)
    q, = result
    need(q['params']['request_role']==P.ROLE and q['id'] not in graph[0]
         and set(q['needs'])<=projected[0].keys(),'foreign environment provider proposal')
    return result
