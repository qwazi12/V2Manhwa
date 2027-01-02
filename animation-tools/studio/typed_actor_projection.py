"""Audit one original scene's actual C2 declarations without issuing approvals.

Shared source design and per-actor plan work remain distinct. A bound worker
can still owe direct parents, native checks and independent signatures.
"""
from pathlib import Path
from collections import Counter
from dataclasses import replace

from studio import department_stage_requests as DS, typed_component_projection as C

PC,TA,TP,need = C.PC,C.TA,C.TP,C.need
STEMS = ('design-observation','design-recipe','design-view',*TA.SUCCESSORS)


def project(project,scope,home,graph,req):
    """Only production_contract.examine consumes the projected bindings."""
    from studio import typed_evidence_projection as evidence
    rules,audit = evidence.project(project,scope,home,graph,req)
    if audit is scope or C.TR.PACK not in graph[0]:
        return rules,audit
    row, = scope[TP.FIELD]
    cast = row['actors']
    need(sorted(cast)==sorted(scope['cast']) and len(set(cast))==len(cast),
         'Local scene and original design cast differ.')
    # Replay all shared job, raw view, pack and original actor edges through
    # the same derivation used for the current component request.
    actual,groups = {},{}
    C._actors(project,scope,graph,Path(home).resolve(),actor_stages=actual,return_groups=groups)
    need(set(actual)=={stem+'@'+who for who in cast for stem in STEMS},
         'Incomplete or foreign C2 actor roles.')
    bound = dict(audit['bindings'])
    aux = audit['auxiliary']
    used = {sid for ids in bound.values() for sid in ids}
    local = TP.validate_shape(scope,project)
    by,out,edges,_,selected,guards = graph
    from studio import typed_component_inputs as CI
    pair = CI.planned(by)
    need(len(pair)==2 and all(bound.get(k)==[sid] for k,sid in zip(CI.PLAN,pair))
         and all(bound.get(k)==[k] for k in CI.SCENE),'Unbound actor authorizations.')
    rules = dict(rules)
    added = set()
    for role,ids in actual.items():
        rule = rules[role]
        need(role not in bound and rule==req[role] and not rule.optional
             and rule.mode=='production' and rule.department=='character-design'
             and ids and (rule.many or len(ids)==1),'Invalid C2 role or multiplicity.')
        if role.partition('@')[0] in ('design-observation','design-recipe'):
            # Keep all native job, pack and plan requirements. The two scene
            # inputs are additional evidence and must never replace any of them.
            need(set(CI.PLAN)<=set(rule.direct) and not set(CI.SCENE).intersection(rule.direct)
                 and rule.exact_parent_kinds,'Changed original actor obligations.')
            counts = Counter(dict(rule.exact_parent_kinds))
            counts.update([TA.SAS.SOURCE,TA.OA.KIND])
            rule = rules[role] = replace(rule,direct=(*rule.direct,*CI.SCENE),
                                         exact_parent_kinds=tuple(sorted(counts.items())))
        DS._bound_role(role,rule,ids,graph,scope)
        for sid in ids:
            st = by[sid]
            need(aux.count(sid)==1 and sid not in used and sid not in added and sid not in local
                 and len(out[sid])==1 and out[sid][0]['id']==sid
                 and list(selected[sid])==st['inputs'] and list(guards[sid])==st['guard_inputs']
                 and edges[sid]==set(st['needs']),'Hidden, reused or changed C2 declaration.')
            added.add(sid)
        bound[role] = list(ids)

    # The actual scene must consume these exact actors' sheets and rigs.
    # Geometry also replays the independent camera articulation guards.
    TP._geometry(row,graph,bound)
    assets = list(selected[row['stages']['actor_binding']])[4:]
    width = len(TP.TL.AB.ROLES)
    for n,who in enumerate(cast):
        package = dict(zip(TP.TL.AB.ROLES,assets[n*width:(n+1)*width],strict=True))
        need(bound['character-sheet@'+who]==[package['sheet']]
             and bound['skeleton@'+who]==[package['rig']],
             'Different actor sheet or rig in local scene.')
    from studio import typed_cast_projection as shared
    updated = dict(audit,bindings=bound,auxiliary=[sid for sid in aux if sid not in added])
    return shared.project(project,updated,home,graph,rules,groups)
