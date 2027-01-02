"""Extend the typed runtime graph with its ordinary local production roles.

Only static declarations. The existing runtime and ordinary workers still
require signed source and reading, independent reviews, and private scope.
No supplied pin, draft plan or actor name is evidence of approval.
"""
from pathlib import Path

from assets import scene_ordinary_actor_binding as AB
from motion import scene_ordinary_geometry as G, scene_ordinary_motion as N, worker as W
from plan import schema as X
from series import scene_asset_source as SAS
from studio import department_graph as DG, production_contract as PC, run as RUN
from studio import reader_commit_reveal as CR, reader_work_orders as RO
from studio import scene_ordinary_plan as OP, scene_pipeline_requests as SP

need = SP.need
MODES = (OP.MODE, *G.MODES, AB.MODE, *N.MODES)


def _inputs(graph, work, intrinsic, current):
    """Check the native reading chain and every actor package selected by it.

    project_structure already checks the typed source, combined intrinsic,
    local metric and runtime chain. Check the exact selected protocol here
    without re-opening private source or reader documents.
    """
    by, out, _, _, selected, guards = graph
    owners = {o['id']:(sid, o) for sid, items in out.items() for o in items}

    def pinned(i, kind):
        if i not in current or i not in owners:
            raise SP.Missing('missing current typed input '+i)
        SP.pin_shape(current[i], kind)
        sid, o = owners[i]
        need(o['kind'] == kind and not by[sid].get('diagnostic'), 'foreign or draft typed input '+i)
        if kind == 'data':
            need(o.get('source') and current[i]['sha256'] == o.get('hash'), 'stale typed input '+i)
        return sid

    def exact(p, kind):
        i = SP.exact_pin(current, p)
        pinned(i, kind)
        return i

    def parents(i, kind, mode):
        sid = pinned(i, kind)
        need(RUN.coordinator_mode(by[sid]) == mode and not guards[sid],
             'wrong producer or guard in typed input '+i)
        return list(selected[sid])

    raw = exact(work['raw_source'], 'data')
    source = exact(work['source'], 'story-source')
    reading = exact(work['reading'], 'story-reading')
    need(parents(source, 'story-source', 'normalize-source') == [raw], 'foreign original source')
    read = parents(reading, 'story-reading', 'normalize-reading')
    if len(read) != 10:
        raise SP.Missing('native reader orders, commitment, reveals, register and comparison required')
    need(read[:2] == [raw, source], 'foreign normalized story in reading')
    first, second, review, attest, orders, reveal, register, comparison = read[2:]
    order_inputs = parents(orders, RO.KIND, RO.KIND)
    need(len(order_inputs) == 3 and order_inputs[:2] == [raw, source], 'foreign addressed reader work')
    need(parents(register, CR.REGISTER_KIND, CR.REGISTER_KIND) == [reveal]
         and parents(comparison, CR.COMPARISON_KIND, CR.COMPARISON_KIND) == [reveal],
         'reader results belong to another reveal')
    revealed = parents(reveal, CR.REVEAL_SET, CR.REVEAL_SET)
    committed = parents(revealed[0], CR.COMMIT_SET, CR.COMMIT_SET)
    roots = [raw, order_inputs[2], first, second, review, attest, *revealed[1:3], *committed[1:]]
    need(revealed[3:] == [first, second] and committed[0] == orders and len(set(roots)) == 10,
         'wrong reader pair, commitment scope or repeated reader input')
    for i in roots:
        pinned(i, 'data')

    wi = exact(work['source_work'], SAS.WORK)
    authority = exact(intrinsic['source_authority'], SAS.SOURCE)
    ai = exact(intrinsic['actor_binding'], AB.A.KIND)
    ii = exact(work['intrinsic'], SP.I.KIND)
    need(parents(wi, SAS.WORK, SAS.WORK) == [authority]
         and set(parents(authority, SAS.SOURCE, SAS.SOURCE)) == {raw, source, reading}
         and {wi, ai} <= set(parents(ii, SP.I.KIND, SP.I.MODE)), 'foreign source design work')
    package = set(parents(ai, AB.A.KIND, AB.A.MODE))
    cast, used = {}, set()
    for row in intrinsic['actors']:
        who = row['source_entity']
        canonical = SAS.OA.entity(work['raw_source']['sha256'], who)
        assets = {k:exact(row[k], kind) for k, kind in AB.ROLES.items()}
        ids = set(assets.values())
        need(who not in cast and row['canonical_entity'] == canonical
             and row['asset_actor'] == SAS.DA.stable_actor(canonical)
             and len(ids) == len(assets) and not used & ids, 'aliased or foreign typed actor')
        pair = {assets['sheet'], assets['rig']}
        need(set(selected[owners[assets['rig']][0]]) == {assets['sheet']}
             and all(pair <= set(selected[owners[assets[k]][0]]) for k in ('pack', 'adoption', 'articulation'))
             and assets['pack'] in selected[owners[assets['adoption']][0]], 'mixed actor package')
        used.update(ids)
        cast[who] = assets
    need({wi, authority, *used} <= package and len(package) == len(used)+3,
         'actor package differs from current intrinsic producer')
    return cast


def continuation(project, home, inputs, current_pins, *, root=SP.ROOT):
    """Same exact input packet as continue-scene. Never bind a global plan."""
    from studio.chapter_pipeline_requests import _reuse_lookup
    need(project.get('source', {}).get('origin') == SAS.OS.ORIGIN,
         'original typed story source required')
    home, root = Path(home).resolve(), Path(root).resolve()
    base = SP.continuation(project, home, inputs, current_pins, root=root)
    if base['project'] is None:
        return base
    doc = base['project']
    graph = PC.project_structure(doc, RUN.PL.POLICY, root, home)
    by, out, _, _, selected, guards = graph
    _, work = SP.document(inputs['metric_work'], SP.M.KIND, current_pins)
    ip, intrinsic = SP.document(inputs['intrinsic'], SP.I.KIND, current_pins)
    try:
        cast = _inputs(graph, work, intrinsic, current_pins)
    except SP.Missing as e:
        return dict(format=SP.RULES, status='HOLD_MISSING_EXACT_PREREQUISITES', holds=[str(e)],
                    requests=[], project=None, can_execute=False, production_release=False)

    reuse = _reuse_lookup(doc, home, root, selected, guards)
    owners = {o['id']:sid for sid, items in out.items() for o in items}
    requests, scenes = [], []

    def add(label, mode, ids, guard=()):
        sid = 'tl-' + PC.digest([project['name'], runtime, label])[:24]
        all_ids = [*ids, *guard]
        deps = list(dict.fromkeys(owners[i] for i in all_ids))
        need(len(all_ids) == len(set(all_ids)) and
             set(all_ids) == {o['id'] for d in deps for o in out[d]}, 'extra local input or guard')
        q = dict(id=sid, mode=mode, needs=deps, inputs=ids, params=dict(output_id=sid))
        worker, _, outputs = DG.declaration(mode, sid, q['params'])
        old = reuse(q, worker, outputs[0], guard)
        if old is not None:
            output = old['makes'][0]['id']
            need((sid not in by or sid == old['id']) and (sid not in owners or sid == output),
                 'conflicting existing local declaration')
            return output
        need(sid not in by and sid not in owners, 'changed local declaration or conflicting ID')
        requests.append(q)
        owners[sid], out[sid] = sid, outputs
        return sid

    seen = set()
    for b, item, job in zip(base['scene_bindings'], inputs['metric_returns'], work['scenes']):
        _, ret = SP.document(item['record'], SP.LM.RETURN, current_pins)
        plan = ret['proof']['source_plan']
        actors = [r['actor'] for r in b['actors']]
        need(plan['plan_sha256'] == X.sha({k:v for k,v in plan.items() if k != 'plan_sha256'})
             and job['local_work_sha256'] == X.sha({k:v for k,v in job.items() if k != 'local_work_sha256'})
             and [u['id'] for u in plan['source']['units']] == job['source_units']
             and [a['event'] for a in plan['actions'] if a['role']=='told'] == job['source_events']
             and [p['id'] for p in plan['props']] == [p['source_entity'] for p in job['prop_intrinsics']]
             and [a['id'] for a in plan['characters']] == actors
             and [p['id'] for p in plan['places']] == [b['location']]
             and plan['timing']['frames']*10 == b['global_native_range'][1]-b['global_native_range'][0]
             and plan['reader']['recorded_as'] == 'fixture' and plan['reader']['review'] is None
             and plan['status'] == 'COMPLETE' and not plan['unresolved']
             and not any(f['verdict'] == 'FAIL' for f in X.check(plan)),
             'changed local plan, scene, cast or duration')
        seen.update(actors)
        rigs, sheets, joints = ([cast[a][k] for a in actors] for k in ('rig','sheet','articulation'))
        assets = [cast[a][k] for a in actors for k in AB.ROLES]
        runtime, metric = b['plan'], b['metric_return']
        p = add('plan', OP.MODE, [runtime])
        layout = add('layout', G.LAYOUT, [p, metric])
        stage = add('stage', G.STAGE, [p, layout, b['stage']])
        binding = add('actors', AB.MODE, [p, layout, stage, ip['id'], *assets])
        motion = add('motion', N.MOTION, [p, layout, stage, binding, *rigs, *sheets, *joints,
                                          inputs['segment_model']['id']])
        camera = add('camera', N.CAMERA, [p, stage, motion, binding, *rigs], joints)
        scenes.append(dict(scene=b['scene'], actors=actors, source_plan_sha256=plan['plan_sha256'],
                           local_metric=metric, runtime_plan=runtime, runtime_stage=b['stage'],
                           plan=p, layout=layout, stage=stage, actor_binding=binding, motion=motion, camera=camera))
    need(seen == set(cast), 'omitted typed actor')
    if requests:
        doc = DG.extend(doc, requests, home, root=root)['project']
    have = [o['id'] for st in doc['stages'] if not st.get('diagnostic')
            for o in st.get('makes', []) if o['kind'] == 'plan-2' or st['run'][-1] in MODES]
    want = {r[k] for r in scenes for k in ('plan','layout','stage','actor_binding','motion','camera')}
    need(len(want)==6*len(scenes),'duplicated local production role')
    if len(scenes)==1 and any(st.get('run',[None])[-1]=='compile-plan' for st in by.values()):
        # C2 for one world requires its own original-source plan. That plan
        # cannot replace the independently projected ordinary scene plan.
        from studio import typed_plan_bindings as TP
        design = TP.design_plan(project,home,graph)
        need(design not in want,'original design plan reused for a projected scene')
        want.add(design)
    need(set(have)==want and len(have)==len(want),'global or foreign ordinary local stages')
    return dict(base, project=doc, requests=[*base['requests'], *requests], ordinary_scenes=scenes,
                actual_source_grant_verified=False, media_authorized=False)
