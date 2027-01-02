"""Bind the original typed story to its plan and character source record.

Called inside next_metadata after the native reader protocol and character
orders have been replayed. Static offers carry no authority. Only the
runner can establish the actual source grant, reviews and artifact gates.
"""
from collections import Counter
from pathlib import Path

from motion import worker as W
from plan import readings as RD, story_scene_assembly as SA
from series import original_source_record as OS
from studio import department_graph as DG, department_stage_requests as DS
from studio import production_contract as PC, project_factory as PF, run as RUN

CONTEXT = 'character-source-context'
READING = 'reading-comparison'
READY = 'DECLARATION_READY_NOT_APPROVED'
need = PC.need


def _scene_required(project, scope, home, graph, *, documents=False):
    """Reuse the factory comparison only to rule out a global physical plan.

    The diagnostic register is never selected for production. The registered
    normalization worker independently replays the signed reveal register.
    """
    by, out, _, _, selected, guards = graph
    bound = scope['bindings']
    need(project['source']['origin'] == OS.ORIGIN, 'original typed story required')
    for role in ('source', 'reader-first', 'reader-second', 'reader-review',
                 'reader-attestations', 'reader-roster'):
        need(bound.get(role) == [DS.ROOTS[role]], 'substituted factory input '+role)
    need(bound.get('source-normalized') == ['source-normalization']
         and bound.get('reader-work-orders') == ['reader-work-orders']
         and bound[READING] == ['reading-normalization'], 'foreign normalized source or reader stage')

    def raw(role):
        sid = DS.ROOTS[role]
        item, = out[sid]
        path = Path(item['path'])
        need(path.is_relative_to(home) and path.suffix.lower() in ('.json', '.txt', '.md')
             and by[sid]['files'] == [str(path)] and item.get('source')
             and item['kind'] == 'data' and not guards[sid] and not selected[sid],
             'unexpected source or reader path')
        return PF.ref_bytes(dict(path=str(path), sha256=item['hash']), home, role)

    text, _ = PF.source_text(raw('source'), 'typed-text')
    result = RD.compare(text, [raw('reader-first'), raw('reader-second')],
                        W.exact_json(raw('reader-register'), 'planning register'),
                        review=W.exact_json(raw('reader-review'), 'independent review'))
    reading = result['reading']
    need(not (result['disagreements'] or result['ungrounded'] or reading['unresolved'])
         and len(reading['readers']) == 2 and all(r['recorded_as']=='live' for r in reading['readers'])
         and sorted(e['id'] for e in reading['entities'] if e['kind']=='character') == sorted(scope['cast']),
         'unresolved original reading, offline reader or different cast')
    if documents:return PF.STORY.text_source(text,'typed story'),reading
    return SA.requires_scene_assembly(reading)


def _request(rule, mode, bound, graph):
    by, out, _, ancestors, selected, guards = graph
    need(rule.mode == 'production' and not (rule.many or rule.guard_direct or rule.any_direct
         or rule.ancestors or rule.any_ancestors or rule.rate), 'unexpected typed source contract')
    deps = [sid for k in rule.direct for sid in bound[k]]
    inputs = [item for sid in deps for item in out[sid]]
    ids = [o['id'] for o in inputs]
    need(len(rule.direct) == len(set(deps)) == len(deps) == len(set(ids)) == len(ids)
         and Counter(o['kind'] for o in inputs) == Counter(dict(rule.exact_parent_kinds))
         and not any(by[i].get('diagnostic') for d in deps for i in {d, *ancestors[d]}),
         'wrong typed source input multiplicity or diagnostic ancestry')
    if mode == 'compile-plan':
        reading, = bound[READING]
        need(not guards[reading] and set(ids) == set(selected[reading]) | {out[reading][0]['id']},
             'plan must select exactly the current normalized reading and its direct inputs')
    sid = 'auto-' + rule.id
    return dict(id=sid, mode=mode, needs=deps, inputs=ids, params=dict(output_id=sid))


def _check(stage, rule, request):
    mode, sid = request['mode'], request['id']
    worker, department, makes = DG.declaration(mode, sid, request['params'])
    need(worker in rule.workers and department == rule.department
         and Counter(o['kind'] for o in makes) == Counter(dict(rule.kinds))
         and stage == dict(id=sid, department=department, needs=request['needs'], inputs=request['inputs'],
                           guard_inputs=[], run=['{py}',worker,mode], makes=makes, retries=0)
         and RUN.coordinator_mode(stage) == mode and not RUN.media_stage(stage),
         'wrong typed source producer, output, direct evidence or guard')


def _retimed(requirements, bound, graph):
    """The original plan alone cannot stand in for reviewed narration timing."""
    by, out, _, _, selected, guards = graph
    for role in ('narration', 'reviewed-narration-timing', 'plan'):
        rule = requirements[role]
        need(role in bound and all(k in bound for k in rule.direct),
             'missing reviewed narration predecessor')
        sid, = bound[role]
        stage = by[sid]
        deps = [i for k in rule.direct for i in bound[k]]
        parents = [o for d in deps for o in out[d]]
        mode = PC.expected_coordinator(role, audio_mode='spoken')
        need(stage.get('run') == ['{py}', RUN.NARRATION_WORKER, mode]
             and RUN.coordinator_mode(stage) == mode and not stage.get('diagnostic')
             and not guards[sid] and set(stage['needs']) == set(deps)
             and set(selected[sid]) == {o['id'] for o in parents}
             and Counter(o['kind'] for o in parents) == Counter(dict(rule.exact_parent_kinds)),
             'foreign narration timing or unreviewed plan')


def _current(m, project, graph, ids):
    """An in-process caller must provide actual current receipts and witnesses."""
    from manifest import Manifest
    from studio import signer, lineage
    from finish import production_cels as CEL
    from world import precipitation_coordinator as tree

    need(type(m) is Manifest and m.project == project['name']
         and Path(m.trust).resolve() == signer.PINNED.resolve()
         and m.d['source'].get('origin') == OS.ORIGIN and m.source_ok(),
         'current signed original source required')
    by, out, _, _, selected, guards = graph
    owners = {o['id']:(sid,o) for sid in by for o in out[sid]}
    live, ctx, rec = tree.selected_tree(m, PC.ROOT, project, ids, [])
    need(live.d == m.d and not lineage.unproven(live, ids, project['stages']),
         'stale original source receipt')
    for i, (path, a) in rec.items():
        if a['kind'] == 'code':
            continue
        sid, o = owners[i]
        need(a['kind'] == o['kind'] and a['draft'] is False
             and set(CEL.noncode(a, rec)) == set(selected[sid])
             and {j for j in CEL.guarded(a) if rec[j][1]['kind'] != 'code'} == set(guards[sid]),
             'current typed producer ancestry differs')
        if o.get('source'):
            need(o['hash'] == a['sha256'] and path == Path(o['path']), 'wrong registered story input')
        else:
            parts = Path(a['path']).parts
            need(parts[:2] == ('.store',sid) and parts[3:] == Path(o['path']).parts,
                 'wrong registered story output')
    CEL.approved(ctx, live, ids)
    need(live.source_ok() and live.d == m.d, 'typed input changed during verification')


def metric_request(project,home,requirements,bound,graph):
    from motion import layout_requirements_record as MR
    by,out=graph[:2]
    role=MR.REQUEST
    if role not in requirements:return None
    rule=requirements[role]
    matches=[sid for sid in by if any(o['kind']==role for o in out[sid])]
    need(matches==bound.get(role,[]) and len(matches)<=1,'hidden or duplicate metric source work')
    need(rule.direct==('plan','source-normalized',CONTEXT) and not (
         rule.many or rule.guard_direct or rule.any_direct or rule.any_ancestors or rule.ancestors),
         'unexpected metric work contract')
    missing=[k for k in rule.direct if k not in bound]
    if missing:
        need(not matches,'missing metric dependencies')
        return dict(role=role,department=rule.department,proposal=None,status='WAIT_DEPENDENCIES',missing=missing)
    deps=[s for k in rule.direct for s in bound[k]]
    inputs=[o['id'] for sid in deps for o in out[sid]]
    need(len(deps)==len(set(deps))==len(inputs)==3,'ambiguous typed metric work')
    sid='auto-'+role
    q=dict(id=sid,mode=role,needs=deps,inputs=inputs,params=dict(output_id=sid))
    if matches:
        need(matches==[sid],'foreign metric work declaration')
        st=by[sid]
    else:
        st=DG.extend(project,[q],home,render_mode=project.get('render_mode'))['project']['stages'][-1]
    _check(st,rule,q)
    verify_metric(by,st)
    if not matches:
        return dict(role=role,department=rule.department,status=READY,proposal=q,missing=[],
                    production_release=False,media_authorized=False,execution_authorized=False,
                    provider_authorized=False)


def verify_metric(by,st):
    from motion import layout_requirements_record as MR
    ids=st.get('needs',[])
    need(len(ids)==len(set(ids))==3 and all(i in by for i in ids)
         and not st.get('diagnostic') and not st.get('guard_inputs') and not RUN.media_stage(st)
         and st['department']=='layout' and st['run']==['{py}',MR.WORKER,MR.REQUEST]
         and st['makes']==[MR.declaration(MR.REQUEST,st['id'])], 'exact metric work declaration required')
    plan,source,context=[by[i] for i in ids]
    need(all(len(by[i].get('makes',[]))==1 and not by[i].get('diagnostic') and
             not by[i].get('guard_inputs') and not RUN.media_stage(by[i]) for i in ids),
         'current unique typed metric inputs required')
    p,s,c=[by[i]['makes'][0] for i in ids]
    need([p['kind'],s['kind'],c['kind']]==['plan-2','story-source','original-story-source-record']
         and [RUN.coordinator_mode(by[i]) for i in ids]==['compile-plan','normalize-source','original-source']
         and st.get('inputs')==[p['id'],s['id'],c['id']] and s['id'] in plan['inputs']
         and {s['id'],p['id']}<=set(context['inputs']) and source['id'] in plan['needs']
         and {source['id'],plan['id']}<=set(context['needs']),
         'metric work requires the same source, original plan and exact authority')


def verify_performance(project,stage):
    """Keep the wordless source chain exact on independently re-pinned projects."""
    from studio import typed_audio_intent as TAI
    from motion import source_performance as SF
    by={s['id']:s for s in project['stages']}
    ids=stage['needs']
    need(len(by)==len(project['stages']) and len(ids)==len(set(ids))==4 and ids[-1]==TAI.ROOTS[0],
         'exact typed performance source roster required')
    TAI.exact_stage(project)
    plan,source,reading=[by[i] for i in ids[:3]]
    need(all(len(st.get('makes',[]))==1 and not st.get('diagnostic') and not st.get('guard_inputs')
             for st in (plan,source,reading)) and
         [RUN.coordinator_mode(st) for st in (plan,source,reading)]==['compile-plan','normalize-source','normalize-reading'],
         'current typed plan, normalized story and independent comparison required')
    p,s,r=[st['makes'][0] for st in (plan,source,reading)]
    need([p['kind'],s['kind'],r['kind']]==['plan-2','story-source','story-reading']
         and {s['id'],r['id']}<=set(plan['inputs']) and s['id'] in reading['inputs']
         and TAI.ROOTS[2] in source['needs'] and stage['inputs']==[p['id'],s['id'],r['id'],TAI._roots(project)[0][0]]
         and stage['run']==['{py}',SF.WORKER,SF.KIND] and stage['department']=='planning'
         and not (stage.get('diagnostic') or stage.get('guard_inputs') or RUN.media_stage(stage))
         and stage['makes']==[SF.declaration(SF.KIND,stage['id'])],
         'performance requirements need the current plan, source, reading and original intent')


def enrich(project, scope, home, rows, requirements, *, manifest=None):
    """Extend only the factory's native typed-story scope, once per story."""
    if (scope['source_mode'] != 'typed-text' or scope.get('character_mode') != 'native-generated'
            or 'character_order_scope' not in project):
        return rows
    bound = scope['bindings']
    base = 'original-plan' if scope['audio_mode']=='spoken' else 'plan'
    phases = {base:'compile-plan', CONTEXT:'original-source'}
    performance=RUN.SOURCE_PERFORMANCE_MODES[0]
    if base=='plan' and performance in requirements:
        phases[performance]=performance
    home = Path(home).resolve()
    graph = PC.project_structure(project, RUN.PL.POLICY, PC.ROOT, home)
    by = graph[0]
    updates = {}
    # The separate scene-design worker binds source authority and work orders.
    # It cannot stand in for a plan-based owner intent or sign that intent.
    need('original-design-intent' not in bound or requirements['original-design-intent'].workers,
         'no current plan-based intent producer for typed original design')
    from studio import typed_performance_requests as TPR
    local_performance = TPR.local_stage(by)
    for role, mode in phases.items():
        actual = [sid for sid, stage in by.items() if stage.get('run', [None])[-1] == mode
                  and not (mode==TPR.P.KIND and sid==local_performance)]
        need(actual == bound.get(role, []) and len(actual) <= 1, 'hidden or duplicate typed '+role)
    local = READING in bound and _scene_required(project, scope, home, graph)
    if local:
        from studio import typed_plan_bindings as TP
        rows=TP.enrich(project,scope,home,rows,graph,manifest=manifest)
        from studio import typed_multi_plan as MP
        rows=MP.enrich(project,scope,home,rows,manifest=manifest)
        # The existing whole-story performance producer requires one compiled
        # plan. Local producers must never let that prerequisite disappear.
        if performance in phases:
            missing=[k for k in requirements[performance].direct if k not in bound]
            need(missing and performance not in bound,'singleton performance cannot replace local scenes')
            rows=[dict(row,status='WAIT_DEPENDENCIES',missing=missing,proposal=None,
                       detail='Current local performance inputs required.',provider_authorized=False,
                       production_release=False,execution_authorized=False,media_authorized=False)
                  if row['role']==performance else row for row in rows]
        return rows
    if base == 'original-plan' and 'plan' in bound:
        _retimed(requirements, bound, graph)
    for role, mode in phases.items():
        rule = requirements[role]
        need(PC.expected_coordinator(role, source_mode='typed-text', audio_mode=scope['audio_mode'],
                                     character_mode=scope['character_mode'], render_mode=scope['render_mode']) == mode,
             'unexpected coordinator for typed '+role)
        missing = [k for k in rule.direct if k not in bound]
        row = dict(role=role, department=rule.department, missing=missing, proposal=None,
                   execution_authorized=False, media_authorized=False, provider_authorized=False,
                   production_release=False)
        if missing:
            need(role not in bound, 'whole plan or source context cannot bypass missing inputs')
            row.update(status='WAIT_DEPENDENCIES', detail='Exact typed source and reading inputs required.')
            updates[role] = row
            continue
        request = _request(rule, mode, bound, graph)
        if role in bound:
            _check(by[bound[role][0]], rule, request)
            if role==performance:verify_performance(project,by[bound[role][0]])
            if manifest is not None and role in (CONTEXT,performance):
                _current(manifest, project, graph, [request['id']])
            continue
        if mode == 'compile-plan':
            # Preserve every existing rejection from the fixed planner.
            old, = [r for r in rows if r['role'] == role]
            if old['status'] != READY:
                continue
            need(old['proposal'] == request, 'typed plan differs from the fixed planner')
        if manifest is not None:
            _current(manifest, project, graph, request['inputs'])
        stage = DG.extend(project, [request], home, render_mode=scope['render_mode'])['project']['stages'][-1]
        _check(stage, rule, request)
        if role==performance:verify_performance(project,stage)
        row.update(status=READY, proposal=request, detail='Current source, reader and plan approvals remain required.')
        updates[role] = row
    if base=='plan':
        request=metric_request(project,home,requirements,bound,graph)
        if request is not None:updates[request['role']]=request
    if CONTEXT in bound and not requirements['original-design-intent'].workers:
        intent, = [r for r in rows if r['role']=='original-design-intent']
        need(intent['proposal'] is None, 'unsupported plan-based design offer')
        updates[intent['role']] = dict(intent, status='EXACT_DECLARATION_HELD',
            detail='No plan-based intent worker is registered. Source-first choices remain separate.')
    return [updates.get(r['role'],r) for r in rows]
