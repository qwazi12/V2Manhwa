"""Read-only census of the typed setup planner's current declaration closure.

Each distinct contract role is counted once. Scene totals also count each
projection, so a shared input or command can cover several rows. A many-role
is one obligation, never an estimate of the eventual number of artifacts.
Missing declarations do not establish how much manual work remains.
"""
from collections import Counter
from pathlib import Path

from studio import department_stage_requests as DS, department_work_roster as DW
from studio import native_character_contract as NC, next_metadata as NM
from studio import production_contract as PC, studio_app as APP

need = PC.need
INPUT = ('source','supplied')


def _bound(rule, req, bound, graph, profile):
    """Only the planner's own bindings. No search for similar output kinds."""
    stages = bound.get(rule.id, [])
    if not stages:
        return []
    DS._bound_role(rule.id,rule,stages,graph,profile)
    by,out,_,anc,selected,guards = graph
    for sid in stages:
        st = by[sid]
        if rule.mode in INPUT:
            need(not st.get('diagnostic') and all(o.get('source') for o in out[sid]),
                 'diagnostic or unpinned input '+rule.id)
            continue
        need(rule.mode in ('production','diagnostic') and not APP.RUN.media_stage(st),
             'unexpected non-metadata stage')
        for keys,actual,choices in ((rule.direct,selected[sid],rule.any_direct+rule.per_request),
                                    (rule.guard_direct,guards[sid],())):
            mandatory = [k for k in keys if not req[k].optional or k in bound]
            need(all(k in bound for k in mandatory),'missing predecessor for '+rule.id)
            expected = {o['id'] for k in mandatory for dep in bound[k] for o in out[dep]}
            alternatives = {o['id'] for k in choices for dep in bound.get(k,[]) for o in out[dep]}
            if actual is guards[sid] and st['run'][1]=='studio/provider_terminal_stage.py':
                from studio import provider_terminal_stage as PT
                need(PT.validate_stage(st)==PT.MODE and len(rule.any_ancestors)==1
                     and st['needs'][-1] in bound[rule.any_ancestors[0]],'wrong process guard')
                expected.add(st['needs'][-1])
            if actual is guards[sid] and rule.kinds==(('provider-billing-record',1),):
                from studio import provider_settlement_stage as PBS
                need(PBS.validate_stage(st)==PBS.MODE and len(rule.any_ancestors)==1
                     and st['needs'][-1] in bound[rule.any_ancestors[0]],'wrong terminal guard for billing')
                expected.add(st['needs'][-1])
            if actual is selected[sid] and rule.kinds==(('provider-request',1),):
                job=next(iter(actual))
                job_sid=actual[job][0]
                expected.update(selected[job_sid])
            need(expected <= set(actual) <= expected | alternatives
                 and (not choices or set(actual) & alternatives), 'changed selected or guarded parents')
        need(all(k in bound and set(bound[k]) <= anc[sid] for k in rule.ancestors if not req[k].optional)
             and (not rule.any_ancestors or any(set(bound.get(k,[])) & anc[sid] for k in rule.any_ancestors)),
             'missing declared ancestry for '+rule.id)
        if rule.exact_parent_kinds is not None:
            need(Counter(o['kind'] for _,o in selected[sid].values()) == dict(rule.exact_parent_kinds),
                 'wrong direct parent counts for '+rule.id)
    return list(stages)


def _counts(rows):
    """Count actual obligations separately from unique workers and input files."""
    counts = Counter()
    for row,ordered in rows:
        counts['required_roles'] += 1
        counts['ordered' if ordered else 'missing_orders'] += 1
        bound = bool(row['stage_ids'])
        if row['mode'] in INPUT:
            counts['required_inputs'] += 1
            counts['pinned_inputs' if bound else 'missing_inputs'] += 1
        else:
            counts['required_stages'] += 1
            counts['declared_stages' if bound else 'missing_stages'] += 1
            if row['mode']=='diagnostic':
                counts['required_diagnostics'] += 1
                counts['missing_diagnostics'] += int(not bound)
    return {k:counts[k] for k in ('required_roles','ordered','missing_orders','required_inputs',
            'pinned_inputs','missing_inputs','required_stages','declared_stages','missing_stages',
            'required_diagnostics','missing_diagnostics')}


def measure(entry, entry_sha256, report_path, report_sha256):
    """Replay the entry, then apply next-metadata --compose-ready in memory.

    A stale entry, incomplete replay or exhausted planning limit is an error,
    never an empty shortfall. No worker, provider or approval is invoked.
    """
    home = Path(entry).resolve().parent
    report, initial, _ = APP.prepared(entry,entry_sha256,report_path,report_sha256)
    refs = report['outputs']
    work = report['character_setup']['character_work']
    orders = PC.strict(APP.ref(refs['department-orders.json'],home))
    profile = orders['profile']
    need(work['source_mode']==profile['source_mode']=='typed-text' and work['status']=='WORK_ORDERS_ONLY'
         and not work['can_execute'] and not orders['execution_authorized'], 'prepared typed orders required')
    raw = APP.ref(report['project'],home)
    pin = refs['production-scope.json']
    frozen = APP.ref(pin,home)
    need(PC.strict(raw)==initial and PC.strict(frozen)==NM.prepared_scope(raw,work,home),
         'entry changed before measuring setup')
    closed = NM.compose_ready(raw,frozen,pin['sha256'],home,limit=128)
    project, scope = closed['project'],closed['scope']
    need(not closed['limit_reached'] and all(closed[k] is False for k in
         ('execution_authorized','media_authorized','release_authorized'))
         and closed['project_sha256']==PC.digest(project)==scope['project_sha256']
         and closed['scope_sha256']==PC.digest(scope), 'unresolved or changed planner result')
    APP.verify_data_graph(project)
    graph = PC.project_structure(project,APP.RUN.PL.POLICY,PC.ROOT,home)
    bound = scope['bindings']
    req = PC.requirements('typed-text',cast=scope['cast'],rates=scope['rates'],**work['profile'])
    from studio import provider_stage_requests as PS
    from studio import provider_position as PP
    from studio import typed_design_requests as TD
    checked_req,checked_bound=TD.context(project,scope,req,graph,home)
    from studio import provider_preflight_stage as PF
    from studio import provider_readiness_stage as RD
    from finish import art_execution as AE
    from studio import art_executor_runtime as RT
    from studio import provider_terminal_stage as PT
    from studio import provider_settlement_stage as PBS
    need(not list(AE.faults(checked_req,checked_bound,graph,home,scope=scope))
         and not list(PBS.faults(checked_req,checked_bound,graph,home,scope=scope))
         and not list(PT.faults(checked_req,checked_bound,graph,home,scope=scope))
         and not list(RT.faults(checked_req,checked_bound,graph,home,scope=scope))
         and not list(PP.faults(checked_req,checked_bound,graph,home))
         and not list(RD.faults(checked_req,checked_bound,graph,home,scope=scope))
         and not list(PF.faults(checked_req,checked_bound,graph,home))
         and not list(PS.request_faults(checked_req,checked_bound,graph,home))
         and not list(PS.attestation_faults(checked_req,checked_bound,graph,home)),
         'provider bindings do not cover the exact current jobs and requests')
    forced = set(PC.ordinary_prop_chain_missing({},profile['render_mode']))
    held = {r['role']:r['status'] for r in closed['remaining']}
    groups, roles, department_orders = {}, {}, {}
    for scene in orders['scenes']:
        label = scene['scene']
        contract = DS.contract(scene,profile)
        rows = {r['role']:r for r in scene['orders']}
        department_orders[label] = {k:r['order_sha256'] for k,r in rows.items()}
        projected = []
        delegated = set(scene['character_roles'])
        for k,rule in contract.items():
            conditional = k in (DW.TURN_ROLES | DW.SEAT_ROLES) and rows[k]['applicable']
            if rule.optional and k not in forced and not conditional:
                continue
            if k not in roles:
                stages = _bound(req[k],req,bound,graph,profile)
                roles[k] = dict(department=rule.department,mode=rule.mode,stage_ids=stages,
                    scenes=[],missing_order_scenes=[],planner_status=held.get(k))
            row = roles[k]
            need((row['department'],row['mode'])==(rule.department,rule.mode),
                 'different role contracts across scenes')
            if rule.department=='character-design':
                actor = NC.actor_of(k)
                job = work['roles'].get(k)
                ordered = bool(job and job['actor']==actor and label+':'+k in delegated
                               and (actor is None or (actor in scene['actors'] and actor in work['actors'])))
            else:
                order = rows.get(k)
                ordered = bool(order and order['applicable'] and order['source_fields']
                               and PC.hash_ok(order['order_sha256']))
            row['scenes'].append(label)
            if not ordered:
                row['missing_order_scenes'].append(label)
            projected.append((row,ordered))
        groups[label] = _counts(projected)
    need(set(roles) >= {k for k,v in req.items() if not v.optional or k in forced},
         'required project role missing from scene roster')
    distinct = _counts((v,not v['missing_order_scenes']) for v in roles.values())
    scoped = {k:sum(g[k] for g in groups.values()) for k in distinct}
    commands = sorted({sid for row in roles.values() if row['mode'] not in INPUT for sid in row['stage_ids']})
    return dict(format='setup-shortfall-1',project_sha256=closed['project_sha256'],
                scope_sha256=closed['scope_sha256'],added=closed['added'],distinct=distinct,
                scoped=scoped,scenes=groups,roles=roles,unique_bound_commands=commands,
                actor_orders={i:j['order_sha256'] for i,j in work['actors'].items()},
                department_orders=department_orders,manual_stages_after_all_inputs=None,
                execution_authorized=False,production_release=False)


def changes(before, after):
    """Compare local order digests, including added or removed roles and actors."""
    def changed(a,b):
        return sorted(k for k in a.keys() | b.keys() if a.get(k)!=b.get(k))
    old,new = before['department_orders'], after['department_orders']
    diff = {k:changed(old.get(k,{}),new.get(k,{})) for k in sorted(old.keys()|new.keys())}
    required = {k:[r for r in names if any(k in report['roles'].get(r,{}).get('scenes',())
                for report in (before,after))] for k,names in diff.items()}
    return dict(actors=changed(before['actor_orders'],after['actor_orders']),
                departments=diff,required_departments=required)
