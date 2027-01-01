"""Exact next character declarations for the current metadata planner.

Source-local design authority stays distinct from the plan-based design
contract. Neither graph construction nor a bound role proves an approval.
"""
from collections import Counter
from pathlib import Path

from assets import original_authoring as OA, scene_design_intent_worker as SI
from motion import worker as W
from series import scene_asset_source as SAS
from studio import character_orders as CO, department_graph as DG
from studio import production_contract as PC, run as RUN


def bind(work, source_sha256=None):
    """Compact immutable project input. Never persist generated worker arguments."""
    PC.need(work.get('format') == 'character-work-orders-1' and work['status'] == 'WORK_ORDERS_ONLY'
            and work['can_execute'] is False and work['production_ready'] is False,
            'explicit current character work orders required')
    PC.need(work['source_mode']=='typed-text' or PC.hash_ok(source_sha256),
            'exact current chapter source pin required')
    return dict(format='character-order-scope-1', actors=work['actors'], work_sha256=PC.digest(work),
                source_sha256=source_sha256)


def _current(scope, binding):
    PC.need(type(binding) is dict and set(binding) == {'format','actors','work_sha256','source_sha256'}
            and binding['format'] == 'character-order-scope-1' and type(binding['actors']) is dict,
            'exact character order scope required')
    PC.need(CO.PROFILE_FIELDS <= scope.keys(), 'explicit character production profile required')
    profile = {k:scope[k] for k in CO.PROFILE_FIELDS}
    PC.need(binding['source_sha256'] in (None, scope['source_sha256']), 'foreign character source pin')
    jobs = binding['actors']
    PC.need(set(jobs) == set(scope['cast']) and len(jobs) == len(scope['cast']),
            'current source character roster differs from production cast')
    if scope['source_mode'] == 'typed-text':
        PC.need(all(j['subject']['canonical_entity'] == OA.entity(scope['source_sha256'], a)
                    for a,j in jobs.items()), 'typed character job from a different source')
    expected = CO._orders(scope['source_mode'], list(jobs.values()), profile, scope['rates'])
    PC.need(bind(expected,binding['source_sha256']) == binding, 'character work, role, guard or profile changed')
    return expected


def _row(role, status, question, missing=(), proposal=None):
    return dict(role=role, department='character-design', status=status, question=question,
                missing=list(missing), proposal=proposal, execution_authorized=False)


def _proposal(project, home, role, request, kind):
    doc = DG.extend(project, [request], home)['project']
    stage = doc['stages'][-1]
    PC.need(RUN.coordinator_mode(stage) == request['mode'] and not RUN.media_stage(stage)
            and stage['department'] == 'character-design' and
            [o['kind'] for o in stage['makes']] == [kind],
            'expected one closed character metadata worker')
    return _row(role, 'DECLARATION_READY_NOT_APPROVED',
                'Which current independent input checks and approvals cover this declaration?', proposal=request)


def _typed(project, home, work, by, out, selected, guards):
    """Resume the source-local factory at the first missing design declaration."""
    def stage(kind, mode=None):
        hits = [i for i in by if any(o['kind'] == kind for o in out[i])]
        PC.need(len(hits) == 1, 'missing or repeated typed source work stage')
        sid = hits[0]
        PC.need(len(out[sid]) == 1 and RUN.coordinator_mode(by[sid]) == (mode or kind) and
                not by[sid].get('diagnostic') and not guards[sid], 'untrusted typed source work stage')
        return sid

    def root(sid):
        PC.need(sid in by and len(out[sid]) == 1 and out[sid][0].get('source')
                and out[sid][0]['kind']=='data' and not by[sid].get('diagnostic'),
                'missing exact character source root '+sid)
        row = out[sid][0]
        p = Path(row['path'])
        PC.need(Path(by[sid]['files'][0]) == p and p.is_relative_to(home) and p.suffix.lower() in ('.json','.txt'),
                'expected local character metadata')
        digest, raw = W.regular(str(p), sid, capture=True)
        PC.need(digest == row['hash'], 'changed character source root '+sid)
        return raw

    authority, jobs = stage(SAS.SOURCE), stage(SAS.WORK)
    source = 'src-story'
    text = root(source)
    source_sha = W.sha(text)
    norm, read = stage('story-source','normalize-source'), stage('story-reading','normalize-reading')
    normalized = [out[source][0]['id'], out[norm][0]['id']]
    PC.need(list(selected[jobs]) == [out[authority][0]['id']]
            and list(selected[norm]) == normalized[:1]
            and list(selected[authority]) == normalized + [out[read][0]['id']]
            and all(j['subject']['canonical_entity'] == OA.entity(source_sha,a)
                    for a,j in work['actors'].items()), 'typed work is not from the selected current source')
    from studio import reader_attestation as RA, reader_work_orders as RO
    roots = ['src-reader-first','src-reader-second','src-reader-register','src-reading-review','src-reader-attestations']
    evidence = {sid:root(sid) for sid in roots}
    ordered = normalized + [out[sid][0]['id'] for sid in roots]
    if RO.KIND in by:
        ordered.append(out[stage(RO.KIND)][0]['id'])
    from studio import reader_stage_requests as RS, reader_commit_reveal as CR
    if 'reading-comparison' in RS.prepared_bindings(project,home):
        ordered.remove(out['src-reader-register'][0]['id'])
        ordered.extend(CR.BIND_KINDS)
    accountability = W.exact_json(evidence['src-reader-attestations'],'reader accountability')
    PC.need(list(selected[read]) == ordered and type(accountability) is dict and accountability.get('format') == RA.FORMAT,
            'reading must select the current independent reader pair, register, review and accountability')
    choice, intent = 'src-scene-design-choices', 'src-scene-design-dispatch'
    if choice not in by:
        PC.need(SI.MODE not in by and intent not in by and 'scene-design-art-jobs' not in by,
                'typed design declaration without creative choices')
        return [_row(SI.MODE, 'SOURCE_OR_REVIEW_REQUIRED',
                     'Which pinned creative choices cover all current subjects?', [choice])]
    choices = W.exact_json(root(choice), 'typed design choices')
    PC.need(choices['format']==SI.CHOICES and choices['source_sha256']==source_sha,
            'creative choices are from another source')
    actors = [s['plan_subject'] for s in choices['subjects'] if s['kind']=='character']
    PC.need(sorted(actors)==sorted(work['actors']), 'choice roster differs from character work')
    # Rebuild from actual frozen reading bytes, not the project claim. A
    # replacement job or local digest with a new scope hash is still foreign.
    from plan import readings as RD
    from studio import character_setup as CS
    from assets import design_dispatch as DD
    comparison = RD.compare(text.decode(), [evidence['src-reader-'+k] for k in ('first','second')],
                            W.exact_json(evidence['src-reader-register'], 'register'),
                            review=W.exact_json(evidence['src-reading-review'], 'review'))
    reading = comparison['reading']
    PC.need(not (comparison['disagreements'] or comparison['ungrounded'] or reading['unresolved']),
            'unresolved typed source comparison')
    profile = dict(production=work['profile'])
    dispatch = None
    if intent in by:
        dispatch = DD.validate_intent(W.exact_json(root(intent), 'typed design dispatch'))
        profile.update(model=dispatch['model'], canvas=dispatch['canvas'])
    replay, expected = CS.typed(text.decode(),source_sha,reading,choices,profile,rates=work['rates'])
    PC.need(replay['character_work']==work and expected==dispatch,
            'typed work or dispatch differs from the exact derived source jobs')
    PC.need('scene-design-art-jobs' not in by or (SI.MODE in by and dispatch is not None),
            'typed design art jobs lack the exact authored intent or selected dispatch')
    for sid, mode, deps, kind in [
            (SI.MODE, SI.MODE, [authority,jobs,source,choice], OA.KIND),
            ('scene-design-art-jobs','design-art-jobs',[jobs,SI.MODE,source,intent],'design-art-job-set')]:
        params = dict(output_id=sid)
        if sid != SI.MODE:
            if work['profile']['character_mode'] != 'native-generated':
                return []
            if intent not in by:
                return [_row(sid, 'SOURCE_OR_REVIEW_REQUIRED',
                             'Which exact approved design intent and candidate profile cover these actors?', [intent])]
            params['scoped'] = True
        request = dict(id=sid, mode=mode, needs=deps, inputs=[out[d][0]['id'] for d in deps], params=params)
        if sid not in by:
            PC.need(not any(RUN.coordinator_mode(st)==mode for st in by.values() if 'run' in st),
                    'foreign or ambiguous typed design stage')
            return [dict(_proposal(project, home, sid, request, kind), auxiliary=True,
                         source_jobs={a:j['canonical_job'] for a,j in work['actors'].items()},
                         actor_requirements={a:j['order_sha256'] for a,j in work['actors'].items()})]
        current = by[sid]
        worker, department, makes = DG.declaration(mode, sid, params)
        PC.need(current['run']==['{py}',worker,mode] and current['makes']==makes and
                current['department']==department and not current.get('diagnostic') and
                current['needs']==deps and list(selected[sid])==request['inputs'] and not guards[sid],
                'existing typed character declaration changed')
    return []


def _canonical(project, home, work, bound, by, out, ancestors, selected, guards):
    """Only singleton metadata roles with unambiguous edges can be composed."""
    roles = work['roles']
    contracts = work['prerequisites'] | roles
    ready = {}
    for name, rule in roles.items():
        required_guards = [k for k in rule['guard_direct'] if not contracts[k]['optional'] or k in bound]
        direct = [k for k in rule['direct'] if not contracts[k]['optional'] or k in bound]
        if name in bound:
            # Removing the guard AND its stage dependency must still fail,
            # even if the remaining graph has a self-consistent complement.
            for sid in bound[name]:
                PC.need(all(k in bound for k in required_guards) and
                        {o['id'] for k in required_guards for dep in bound[k] for o in out[dep]} <= set(guards[sid]),
                        'character role missing its exact guard '+name)
                PC.need(all(k in bound for k in direct) and
                        {o['id'] for k in direct for dep in bound[k] for o in out[dep]} <= set(selected[sid]),
                        'character role missing its exact selected predecessors '+name)
                if rule['coordinator'] is not None:
                    PC.need(not by[sid].get('diagnostic') and RUN.coordinator_mode(by[sid])==rule['coordinator'],
                            'wrong bound character producer '+name)
            continue
        if rule['mode'] in ('source','supplied'):
            ready[name] = _row(name, 'SOURCE_OR_REVIEW_REQUIRED',
                               'Which current independently supplied input covers '+name+'?', [name])
            continue
        missing = [k for k in direct + required_guards if k not in bound]
        if name == 'design-work-orders' and work['source_mode'] == 'chapter-package':
            unresolved = {a:j['holds'] for a,j in work['actors'].items() if j['holds']}
            if unresolved:
                ready[name] = dict(_row(name, 'SOURCE_OR_REVIEW_REQUIRED',
                    'Which approved current panel occurrence and appearance resolve each held character?', missing),
                    subject_holds=unresolved)
                continue
        if missing:
            ready[name] = _row(name, 'WAIT_DEPENDENCIES',
                               'Which exact approved inputs cover the missing roles?', missing)
            continue
        mode = rule['coordinator']
        if (mode not in DG.SINGLE or rule['many'] or rule['rate'] is not None or
                rule['any_direct'] or rule['any_ancestors'] or mode in RUN.MEDIA_MODES):
            ready[name] = _row(name, 'EXACT_WORK_ORDER_OR_MANUAL_SCOPE_REQUIRED',
                               'Which current role-specific job, observation or selected alternative covers '+name+'?',
                               rule['any_direct'] + rule['any_ancestors'])
            continue
        ds = [s for k in direct for s in bound[k]]
        gs = [s for k in required_guards for s in bound[k]]
        PC.need(len(set(ds+gs))==len(ds+gs), 'ambiguous character input and guard binding')
        upstream = set(ds+gs).union(*(ancestors[s] for s in ds+gs))
        missing = [k for k in rule['ancestors'] if not contracts[k]['optional'] and
                   (k not in bound or not set(bound[k]) <= upstream)]
        if missing:
            ready[name] = _row(name, 'WAIT_EXACT_ANCESTRY', 'Which current ancestors establish this role?', missing)
            continue
        unsupported = [k for k in direct + required_guards
                       if contracts[k]['mode'] == 'production' and contracts[k]['coordinator'] is None
                       and not contracts[k]['workers']]
        if unsupported:
            ready[name] = _row(name, 'EXACT_DECLARATION_HELD',
                               'Which trusted producer supplies these exact plan-scoped inputs?', unsupported)
            continue
        for k in direct + required_guards:
            for sid in bound[k]:
                producer = by[sid]
                expected = contracts[k]
                PC.need(not producer.get('diagnostic') and
                        Counter(o['kind'] for o in out[sid]) == Counter(dict(expected['kinds'])),
                        'draft or foreign character dependency '+k)
                if expected['mode'] in ('source','supplied'):
                    PC.need('files' in producer, 'given character dependency must be an original root '+k)
                elif expected['coordinator'] is not None:
                    PC.need(RUN.coordinator_mode(producer)==expected['coordinator'],
                            'wrong character dependency producer '+k)
                else:
                    PC.need('run' in producer and producer['run'][1] in expected['workers'],
                            'missing exact approved producer for character dependency '+k)
        inputs = [o['id'] for d in ds for o in out[d]]
        if rule['exact_parent_kinds'] is not None:
            PC.need(Counter(o['kind'] for d in ds for o in out[d]) == Counter(dict(rule['exact_parent_kinds'])),
                    'wrong character parent multiplicities '+name)
        actor = rule['actor']
        local = work['actors'][actor]['order_sha256'] if actor else None
        sid = 'char-'+PC.digest([name,local])[:32]
        request = dict(id=sid,mode=mode,needs=ds+gs,inputs=inputs,params=dict(output_id=sid, scoped=True))
        worker, dept, kind, _ = DG.SINGLE[mode]
        PC.need(worker in rule['workers'] and dept==rule['department'] and
                dict(rule['kinds'])=={kind:1}, 'character coordinator differs from contract')
        try:
            ready[name] = _proposal(project, home, name, request, kind)
        except (ValueError,KeyError,TypeError,RUN.Invalid) as exc:
            ready[name] = _row(name, 'EXACT_DECLARATION_HELD', str(exc)[:200])
    return ready


def enrich(project, scope, home, rows, *, work=None, manifest=None):
    """Called after next_metadata.propose validates the exact frozen project."""
    binding = project.get('character_order_scope')
    if work is not None:
        current = bind(work,scope['source_sha256'] if scope['source_mode']=='chapter-package' else None)
        PC.need(binding is None or binding==current, 'foreign character order scope')
        binding = current
    if binding is None:
        return rows
    work = _current(scope, binding)
    by, out, _, ancestors, selected, guards = PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,Path(home))
    replacements = _canonical(project, home, work, scope['bindings'], by, out, ancestors, selected, guards)
    result = [replacements.get(row['role'], row) for row in rows]
    if work['source_mode']=='typed-text' and any(o['kind']==SAS.WORK for v in out.values() for o in v):
        result = _typed(project, Path(home), work, by, out, selected, guards) + result
    from studio import character_pose_requests as poses
    from studio import character_batch_requests as batches
    result = batches.enrich(project,scope,home,result,work=work,manifest=manifest)
    return poses.enrich(project,scope,home,result,work=work,manifest=manifest)
