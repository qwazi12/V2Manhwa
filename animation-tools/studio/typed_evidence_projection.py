"""Static one-scene inventory of provider declarations through settlement.

Only the local contract audit sees these bindings. No live issuance, approval,
return or settlement is inferred from a declaration.
"""
from pathlib import Path

from studio import typed_component_projection as C, typed_component_evidence as E

PC,TD,need = C.PC,C.TD,C.need


def _roles(checks,scope):
    # The provider validators look up later shared design records directly
    # in auxiliary. They must never enter a singleton design lane.
    shared = (*(TD.PREFIX+k for k in E.PA.KINDS),*TD.POSITIONS,TD.PREFLIGHT)
    owners = {k:[TD.ROLE] for k in shared}
    names,groups = E._groups(checks,scope)
    for pairs in groups.values():
        for name,key in pairs:
            owners.setdefault(key,[]).append(name)
    return shared,names,owners


def _check_stage(graph,mapped,requests,sid,name,kind):
    by,out,edges,anc,selected,guards = graph
    st = by[sid]
    o, = st['makes']
    rid, = mapped[name]
    expected = []
    if kind in E.PT.KINDS:
        expected = mapped[name.replace('-provider-request','-started',1)]
    elif kind==E.PBS.RECORD:
        expected = mapped[E.PT.roles(name)[1]]
    # A component job descends from the shared design. Count only the
    # actor-specific requests when checking for cross-actor ancestry.
    need(rid in anc[sid] and anc[sid]&requests==({rid} if name!=TD.ROLE else set())
         and o['id']==sid and o['kind']==kind and o['request_role']==name
         and o.get('request_id',rid)==rid and type(st.get('retries')) is int
         and st['retries']==0 and st.get('diagnostic',False) is False,
         'different request, actor or output for provider evidence')
    available = {o['id']:(dep,o) for dep in st['needs'] for o in out[dep]}
    need(list(selected[sid])==st['inputs'] and list(guards[sid])==st.get('guard_inputs')==expected
         and selected[sid].keys().isdisjoint(guards[sid])
         and {**selected[sid],**guards[sid]}==available and edges[sid]==set(st['needs']),
         'foreign selected parent or substituted provider guard')


def project(project,scope,home,graph,req):
    """Retain every original obligation and bind only replayed request evidence."""
    rules,audit = C.project(project,scope,home,graph,req)
    if audit is scope:
        return rules,audit
    home = Path(home).resolve()
    # Replay against the original declarations, before consuming any
    # auxiliary stage. This also checks complete ordered batches per actor.
    checks,mapped = TD.context(project,scope,req,graph,home)
    E._validate(checks,mapped,graph,home,scope)
    shared,names,owners = _roles(checks,scope)
    bound = dict(audit['bindings'])
    aux = audit['auxiliary']
    need(all(bound.get(k)==mapped.get(k) for k in (TD.ROLE,*names))
         and rules.keys().isdisjoint(shared),'ambiguous provider request or role')
    rules = {**rules,**{k:checks[k] for k in shared}}
    requests = {sid for name in names for sid in mapped.get(name,())}
    used = {sid for ids in bound.values() for sid in ids}
    added = set()
    for key,parents in owners.items():
        need(key not in bound and rules[key]==checks[key] and not rules[key].optional,
             'pre-bound or changed evidence contract '+key)
        if key not in mapped:
            continue  # The required role stays missing in the contract report.
        ids = mapped[key]
        (kind,_), = rules[key].kinds
        for name,sid in zip(parents,ids,strict=True):
            need(aux.count(sid)==1 and sid not in used and sid not in added,
                 'hidden or reused provider declaration')
            _check_stage(graph,mapped,requests,sid,name,kind)
            added.add(sid)
        bound[key] = list(ids)
    from studio import typed_paint_projection as paint
    audit = dict(audit,bindings=bound,auxiliary=[i for i in aux if i not in added])
    return rules,paint.project(project,scope,home,graph,rules,audit,checks,mapped)
