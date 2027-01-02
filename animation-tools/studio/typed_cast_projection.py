"""Static inventory of the original cast's four shared C2 return roles.

Only consume groups reconstructed and replayed by typed_component_projection
on this graph. Live receipts, measurements, and each actor's existing native
acquisition obligations remain separate.
"""
from collections import Counter
from pathlib import Path

from studio import department_stage_requests as DS, typed_plan_bindings as TP
from studio import typed_return_requests as TR

PC,TD,need = TR.PC,TR.TD,TR.need
MODES = dict(zip((TR.SOURCE,TR.RAW,TR.BATCH,TR.PACK),
                 (*TR.RUN.DESIGN_MEDIA,*TR.RUN.DESIGN_METADATA),strict=True))


def _rules(count):
    """The five provider witnesses stay auxiliary under their own validators."""
    evidence = tuple(TR.DR.EVIDENCE.values())
    def rule(key,kind,parents,direct,any_direct=()):
        return PC.Role(key,TD.DEPT,((kind,1),),direct=direct,any_direct=any_direct,
                       many=key in (TR.SOURCE,TR.RAW),workers=(TR.RUN.DESIGN_RETURN_WORKER,),
                       exact_parent_kinds=tuple(sorted(Counter(parents).items())))
    source,raw,batch,pack = TR.KINDS
    return {
        TR.SOURCE:rule(TR.SOURCE,source,evidence,(TD.JOB,)),
        TR.RAW:rule(TR.RAW,raw,(*evidence,source),(TD.JOB,),(TR.SOURCE,)),
        TR.BATCH:rule(TR.BATCH,batch,evidence+(raw,)*count,(TD.JOB,TR.RAW)),
        TR.PACK:rule(TR.PACK,pack,(TD.DD.JOB_KIND,batch),(TD.JOB,TR.BATCH)),
    }


def project(project,audit,home,graph,rules,groups):
    """Extend only the audit copy, after complete shared and actor replay."""
    by,out,edges,_,selected,guards = graph
    bound,aux = audit['bindings'],audit['auxiliary']
    local = TP.validate_shape(audit,project)
    need(len(audit[TP.FIELD])==1 and audit['render_mode']=='ordinary-prop'
         and project['stages']==list(by.values()) and TD._home(by)==Path(home).resolve()
         and bound.get(TD.JOB)==[TD.JOB] and len(bound.get(TD.ROLE,()))==1
         and tuple(groups)==tuple(MODES) and not MODES.keys() & (rules.keys() | bound.keys()),
         'foreign, incomplete or pre-bound shared return scope')
    roles = {k:[q['id'] for q in rows] for k,rows in groups.items()}
    declared = TR._declared(graph)
    ordered = [sid for ids in roles.values() for sid in ids]
    count = len(roles[TR.RAW])
    need(count and count==len(roles[TR.SOURCE]) and roles[TR.BATCH]==[TR.BATCH]
         and roles[TR.PACK]==[TR.PACK] and [i for i in by if i in declared]==ordered
         and declared.isdisjoint(local.union(*(set(ids) for ids in bound.values()))),
         'missing, reordered or reused original return stage')
    extra = _rules(count)
    for key,ids in roles.items():
        rule = extra[key]
        DS._bound_role(key,rule,ids,graph,audit)
        for sid,q in zip(ids,groups[key],strict=True):
            st = by[sid]
            need(aux.count(sid)==1 and type(st['retries']) is int and st['retries']==0
                 and TR.RUN.coordinator_mode(st)==q['mode']==MODES[key]
                 and len(out[sid])==1 and out[sid][0]['id']==sid
                 and list(selected[sid])==q['inputs']==st['inputs']
                 and edges[sid]==set(q['needs']) and not guards[sid] and not st['guard_inputs']
                 and Counter(o['kind'] for _,o in selected[sid].values())==dict(rule.exact_parent_kinds),
                 'hidden or changed cast return declaration')

    # One recipe per actor, one materialized view per shared raw declaration.
    used = []
    for who in audit['cast']:
        entity = project['character_order_scope']['actors'][who]['subject']['canonical_entity']
        obs, = bound['design-observation@'+who]
        recipe, = bound['design-recipe@'+who]
        need(list(selected[obs])[:2]==[TD.JOB,TR.PACK]
             and list(selected[recipe])==[*selected[obs],obs],
             'different cast pack in observation and recipe')
        for view in bound['design-view@'+who]:
            parent,raw = selected[view]
            need(parent==recipe and raw in roles[TR.RAW] and raw in selected[TR.BATCH]
                 and selected[TR.BATCH][raw][1]['draws']['actor']==entity,
                 'foreign actor view or candidate')
            used.append(raw)
    need(Counter(used)==Counter(roles[TR.RAW]),'shared cast view missing or reused')
    return {**rules,**extra},dict(audit,bindings={**bound,**roles},
                                auxiliary=[i for i in aux if i not in declared])
