"""Audit the one original scene-design request and its validation guards.

Only its exact declaration enters the inventory. The provider lifecycle
records, component requests and every approval remain separate obligations.
"""
from collections import Counter
from dataclasses import replace
from pathlib import Path

from studio import typed_inventory_projection as source

PC, TD = source.PC, source.TD
PRQ = TD.PRQ


def project(project,scope,home,graph,req):
    """Expand the static audit only. Never persist this as a continuation scope."""
    rules,audit = source.project(project,scope,home,graph,req)
    if audit is scope:
        return rules,audit

    # Use the provider planner's own validation map before any source
    # projection. It checks both distinct design jobs and the dispatch pins.
    home = Path(home).resolve()
    by,out,_,_,selected,guards = graph
    TD.PTI.verify(project,scope,by,out,home,req)
    checks,mapped = TD.context(project,scope,req,graph,home)
    bound = audit['bindings']
    PC.need(TD.ROLE in checks and TD.ROLE not in rules and TD.ROLE not in bound
            and mapped.get(TD.JOB)==bound[TD.JOB], 'wrong source-first design request scope')

    # A request directly selects the exact job and its original parents
    # as well as the four inputs. The proofs must remain guard-only.
    rule = checks[TD.ROLE]
    direct = (TD.JOB,*rules[TD.JOB].direct,*(t+'-input' for t in TD.TOOLS))
    kinds = Counter(k for key in direct for k,n in rules[key].kinds for _ in range(n))
    rule = replace(rule,direct=direct,exact_parent_kinds=tuple(sorted(kinds.items())))
    rules = {**rules,TD.ROLE:rule}
    if TD.ROLE not in mapped:
        # Missing work must appear as a mandatory role in the report.
        return rules,audit
    sid, = mapped[TD.ROLE]
    aux = audit['auxiliary']
    PC.need(aux.count(sid)==1 and not any(sid in ids for ids in bound.values())
            and all(len(bound.get(k,()))==1 for k in (*direct,*TD.TOOLS)),
            'hidden, repeated or incomplete scene design request')

    q = PRQ.proposal(TD.ROLE,rules,bound,graph)
    proofs = sorted(out[bound[key][0]][0]['id'] for key in TD.TOOLS)
    st = by[sid]
    PC.need(sid==q['id'] and type(st.get('retries')) is int
            and st==dict(id=sid,department=rule.department,needs=q['needs'],
                         inputs=q['inputs'],guard_inputs=proofs,run=['{py}',PRQ.WORKER,PRQ.MODE],
                         makes=[PRQ.declaration(**q['params'])],retries=0)
            and list(selected[sid])==q['inputs'] and set(guards[sid])==set(proofs)
            and PRQ.validate_binding(TD.ROLE,st,rules,bound,graph,home),
            'substituted design request, selected job parents or proof guards')
    return rules,dict(audit,bindings={**bound,TD.ROLE:[sid]},
                      auxiliary=[i for i in aux if i!=sid])
