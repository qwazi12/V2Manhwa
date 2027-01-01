"""Draft department orders for the ordinary source-local scene route.

Reuse the production contract and the registered work roster. A local digest
tracks changes to a job, never to an approval. Exact source, reading, plan and
artifact pins remain independently mandatory in the runner.
"""
from plan import planner, readings as RD, schema as X, story
from plan import story_scene_assembly as SA, story_scene_jobs as SJ, story_scene_join as SC
from studio import department_work_roster as DW, production_contract as PC

FORMAT = 'chapter-department-orders-1'
CHOICES = {'source_mode', 'audio_mode', 'character_mode', 'render_mode', 'sound_mode', 'rates'}
need = PC.need


def _profile(value, mode, source, reading, plan_hash):
    need(type(value) is dict and value.get('source_mode') == mode,
         'explicit department profile for this source type required')
    if set(value) == CHOICES:
        value = dict(value, format=DW.PROFILE, source_sha256=source['sha256'],
                     reading_sha256=X.sha(reading), plan_scope_sha256=plan_hash)
    return DW.profile(value, source, reading, plan_hash)


def _scene(scene, plan, profile, panel_roles=()):
    """Group local facts once. Keep editorial offsets and full-source seals
    outside the department digest so an edit upstream cannot move local work.
    Direct input versions are checked separately at declaration and run time.
    """
    need(scene['source_plan_sha256'] == plan['plan_sha256'], 'foreign local department plan')
    facts = {k: X.sha(plan[k]) for k in
             ('characters', 'props', 'places', 'opening', 'actions', 'timing', 'shots')}
    panels = [r['panel'] for r in panel_roles]
    # Bind the actual panel evidence. A corrected crop with the same label
    # changes the visual work even when its transcribed words are identical.
    units = [{k: v for k, v in u.items() if k != 'at'} for u in plan['source']['units']]
    facts.update(units=X.sha(units), panels=X.sha(list(panel_roles)))
    physical = ('characters', 'props', 'places', 'opening', 'actions', 'timing')
    inputs = {
        'intake': ('units', 'panels'),
        'layout': physical + ('panels',),
        'motion': physical,
        'world': physical + ('panels',),
        'sound': physical + ('units', 'shots'),
        'camera': physical + ('shots', 'panels'),
    }
    scope = scene['scene']
    ids = {r['role']: r['id'] for r in scene['roles']}
    delegated, orders = [], []

    def refs(keys):
        return [ids[k] for k in keys]

    for row in scene['roles']:
        role, contract = row['role'], row['contract']
        dept = contract['department']
        if dept == 'character-design':
            delegated.append(row['id'])
            continue
        guards = DW.active_guards(contract, scene['turn_force_scope'])
        deps = dict(inputs=refs(contract['direct']),
                    guards=refs(guards),
                    ancestors=refs(contract['ancestors']),
                    any_direct=refs(contract['any_direct']),
                    any_ancestors=refs(contract['any_ancestors']))
        if contract['per_request']:deps['per_request']=refs(contract['per_request'])
        choice = {'source_mode': profile['source_mode']}
        if dept in ('sound', 'quality', 'compositing', 'planning', 'final'):
            choice.update(audio_mode=profile['audio_mode'], sound_mode=profile['sound_mode'])
        if dept not in ('sound', 'intake'):
            choice.update(render_mode=profile['render_mode'], character_mode=profile['character_mode'])
        if row['rate'] is not None:
            choice['rate'] = row['rate']
        elif dept in ('planning', 'quality', 'render', 'compositing', 'visual-qc'):
            choice['rates'] = profile['rates']
        source = {k: facts[k] for k in inputs.get(dept, facts)}
        digest = X.sha(dict(contract=contract, coordinator=row['coordinator'], choices=choice,
                            facts=source, guards=guards, applicable=row['production_blocking']))
        orders.append(dict(id=row['id'], role=role, department=dept, actor=row['actor'],
                           rate=row['rate'], mode=contract['mode'], coordinator=row['coordinator'],
                           kinds=contract['kinds'], many=contract['many'], optional=contract['optional'],
                           exact_parent_kinds=contract['exact_parent_kinds'],
                           applicable=row['production_blocking'], dependencies=deps,
                           state=row['state'], next_action=row['next_action'],
                           source_fields=list(source), order_sha256=digest))
    return dict(scene=scope, source_plan_sha256=plan['plan_sha256'], source_units=scene['source_units'],
                panels=list(panels), actors=scene['actors'], props=scene['props'], locations=scene['locations'],
                actions=scene['source_actions'], shots=scene['shots'], clock=scene['clock'],
                character_roles=delegated, orders=orders, holds=scene['holds'], production_blocking=True)


def _result(profile, scenes, holds):
    need(scenes and len({s['scene'] for s in scenes}) == len(scenes),
         'empty or duplicate department scene scope')
    return SA.seal(dict(format=FORMAT, profile=profile, scenes=scenes, holds=holds,
                        production_blocking=True, execution_authorized=False,
                        provider_authorized=False, production_release=False), 'orders_sha256')


def prepare(text, comparison, profile, *, chapter=None):
    """Project-entry preview after comparison. No prompt, shot or approval overrides."""
    need(type(comparison) is dict and comparison.get('format') == 'readings-compared-1'
         and not comparison['disagreements'] and not comparison['ungrounded'],
         'independent source comparison has unresolved differences')
    reading = comparison['reading']
    source = story.text_source(text, 'typed story')
    seals = {k: comparison[k] for k in ('request_sha256', 'chapter_context_sha256') if k in comparison}
    need(comparison['source_sha256'] == RD.sha_bytes(text.encode()) == reading['text_sha256']
         and seals == RD.chapter_seals(chapter, text)
         and comparison['readers'] == reading['readers'] and len(reading['readers']) == 2
         and reading['worker'] == RD.WORKER and reading['source_sha256'] == source['sha256']
         and not reading['unresolved'] and not story.check_reading(reading, source),
         'exact grounded reading for this source required')
    holds = ['INDEPENDENT_CURRENT_SOURCE_AND_READER_AUTHORITY_REQUIRED']
    if reading['recorded_as'] != 'live':
        holds.append('FIXTURE_READING_NO_PRODUCTION_AUTHORITY')
    if chapter is None:
        assembly = SA.compile(source, reading)
        jobs = SJ.compile(source, reading, assembly)
        join = SC.compile(source, reading, assembly, jobs)
        pr = _profile(profile, 'typed-text', source, reading, join['join_sha256'])
        roster = DW.compile(source, reading, None, pr, {}, assembly=assembly, jobs=jobs, join=join)
        scenes = [_scene(scene, s['plan'], pr)
                  for scene, s in zip(roster['scenes'], assembly['scenes'])]
        return _result(pr, scenes, holds + roster['cross_scene']['holds'])

    from plan import chapter_scene_native as CN, chapter_scene_metric_scope as MS
    from series import chapter_scene_asset_source as C
    need(chapter['text'] == text and not chapter['chapter_context']['unresolved'],
         'canonical chapter source evidence unresolved or foreign')
    scope = C.source_scope(chapter, source, reading)
    plan = planner.make(source, reading=reading, delivery_rates=SA.RATES)
    schedule = CN.propose_schedule(plan, reading, chapter)
    MS.compile_scope(chapter, source, reading, scope, C.jobs(scope), schedule)
    pr = _profile(profile, 'chapter-package', source, reading, plan['plan_sha256'])
    scenes = []
    for item, origin in zip(schedule['scenes'], scope['scenes']):
        p = item['plan']
        need(not any(x['verdict'] == 'FAIL' for x in X.check(p)), 'chapter local plan check failed')
        scene = DW.local(p, pr, item['scene'], {}, offset=item['new_global_frames'][0], projected=True)
        scenes.append(_scene(scene, p, pr, origin['panel_roles']))
    return _result(pr, scenes, holds + ['CURRENT_APPROVED_CHAPTER_METRIC_RETURNS_REQUIRED'])


def chapter_return(work, metric, item, plan, profile, project, audio_mode):
    """Inside the existing continuation, after its exact metric-return checks.

    Rebind the actual (possibly narration-retimed) plan. A schedule proposal
    from prepare cannot replace a scene's current independent return.
    """
    scope = work['scene_scope']
    pr = DW.pinned_profile(profile, scope['source_sha256'], scope['reading_sha256'],
                           scope['semantic_plan_sha256'])
    need(pr['source_mode'] == 'chapter-package' and pr['audio_mode'] == audio_mode
         and pr['rates'] == PC.rates_of(project)
         and project.get('render_mode', pr['render_mode']) == pr['render_mode'],
         'department profile differs from current chapter, audio intent or delivery')
    need(metric['source_plan_sha256'] == pr['plan_scope_sha256']
         and metric['source_event'] == work['source_event']
         and metric['request_sha256'] == scope['request_sha256']
         and metric['scope_sha256'] == X.sha({k: v for k, v in metric.items() if k != 'scope_sha256'})
         and metric['actual_source_coverage_verified'] is True and metric['production_release'] is False,
         'stale chapter metric evidence')
    sid = item['scene']
    need([s for s in metric['scenes'] if s['scene'] == sid] == [item],
         'foreign chapter metric order')
    source = [s for s in scope['scenes'] if s['scene'] == sid]
    need(len(source) == 1 and source[0]['source_units'] == item['source_units']
         and source[0]['panel_ids'] == item['source_panels']
         and source[0]['panel_roles'] == item['source_panel_roles']
         and source[0]['source_location'] == item['canonical_location']
         and source[0]['source_events'] == item['source_events'],
         'wrong chapter scene source or panel roster')
    start, stop = item['global_frames']
    need(plan['plan_sha256'] == item['local_plan_sha256'] and plan['status'] == 'COMPLETE'
         and not plan['unresolved'] and not any(x['verdict'] == 'FAIL' for x in X.check(plan))
         and [u['id'] for u in plan['source']['units']] == item['source_units']
         and [a['event'] for a in plan['actions'] if a['role'] == 'told'] == item['source_events']
         and stop - start == plan['timing']['frames']
         and item['local_native_range'] == [0, (stop - start) * 10],
         'exact complete chapter local plan, events and clock required')
    scene = DW.local(plan, pr, sid, {}, offset=start, projected=True)
    return _scene(scene, plan, pr, source[0]['panel_roles'])


def typed_roster_request(project, home, profile_id, profile_raw):
    """Propose the existing registered diagnostic for the factory's typed join.

    No extra work order file is accepted. The roster worker independently
    replays the approved source and rejects an unmatched profile at execution.
    """
    from motion import worker as W
    from plan import story_scene_join_record as JR, story_scene_jobs_record as Jobs
    from studio import department_graph as DG, policy as PL, department_work_roster_record as DR
    profile = W.exact_json(profile_raw, 'explicit department profile')
    need(type(profile) is dict and set(profile) == CHOICES | {
             'format', 'source_sha256', 'reading_sha256', 'plan_scope_sha256'}
         and all(PC.hash_ok(profile[k]) for k in ('source_sha256', 'reading_sha256', 'plan_scope_sha256'))
         and profile.get('format') == DW.PROFILE and
         profile.get('source_mode') == 'typed-text' and profile.get('rates') == PC.rates_of(project)
         and project.get('render_mode', profile.get('render_mode')) == profile.get('render_mode'),
         'typed work profile differs from project')
    by, out, _, _, selected, guards = PC.project_structure(project, PL.POLICY, DG.ROOT, home)
    sources = [sid for sid, rows in out.items() if len(rows) == 1 and rows[0]['id'] == profile_id
               and rows[0].get('source') and rows[0]['kind'] == 'data'
               and rows[0].get('hash') == W.sha(profile_raw) and not by[sid].get('diagnostic')]
    joins = [sid for sid, st in by.items() if st.get('run') == ['{py}', JR.WORKER, JR.MODE]
             and st.get('diagnostic') is True and st['makes'] == [JR.declaration(JR.KIND)]
             and not guards[sid] and list(selected[sid]) == [Jobs.KIND]]
    need(len(sources) == len(joins) == 1, 'exact given profile and one typed scene join required')
    inputs = [JR.KIND, profile_id]
    existing = [s for s in by.values() if s.get('run') == ['{py}', DR.WORKER, DR.MODE]]
    if existing:
        need(len(existing) == 1 and existing[0].get('diagnostic') is True
             and set(selected[existing[0]['id']]) == set(inputs) and not guards[existing[0]['id']]
             and existing[0]['makes'] == [DR.declaration(existing[0]['makes'][0]['id'])],
             'conflicting existing typed department roster')
        return None
    request = dict(id=DR.KIND, mode=DR.MODE, needs=joins + sources, inputs=inputs,
                   params={'output_id': DR.KIND})
    stage = DG.extend(project, [request], home)['project']['stages'][-1]
    need(stage.get('diagnostic') is True and stage['makes'] == [DR.declaration(DR.KIND)]
         and stage['run'] == ['{py}', DR.WORKER, DR.MODE], 'unexpected department roster worker')
    return request

def choices(factory, mode, read):
    """Use one current set of production choices across source and scene work."""
    ref = factory.get('department_profile')
    requested = read(ref, 'department profile') if ref is not None else None
    if mode == 'typed-text' and 'typed_scene_design_profile' in factory:
        design = read(factory['typed_scene_design_profile'], 'typed design profile')
        production = design.get('production')
        if production is not None:
            selected = {k: production[k] for k in CHOICES - {'source_mode', 'rates'}}
            selected.update(source_mode=mode, rates=sorted(factory['fps']))
            need(production['environment_mode'] == PC.environment_profile(
                selected['character_mode'], selected['render_mode']),
                'independent supplied world requires a matching department contract')
            need(requested is None or requested == selected, 'conflicting character and department choices')
            requested = selected
        else:
            need(requested is None, 'typed character and department profiles must be bound together')
    if ref is not None:
        need(type(requested) is dict and set(requested) == CHOICES, 'explicit department choices required')
    return requested


def chapter_profile(profile, scope, project, intent):
    pr = DW.pinned_profile(profile, scope['source_sha256'], scope['reading_sha256'],
                           scope['semantic_plan_sha256'])
    need(pr['source_mode'] == 'chapter-package' and pr['rates'] == PC.rates_of(project)
         and project.get('render_mode', pr['render_mode']) == pr['render_mode']
         and (intent is None or intent['narration'] == pr['audio_mode']),
         'department profile differs from chapter project or audio intent')
    result = {k: pr[k] for k in CHOICES - {'source_mode', 'rates'}}
    result['environment_mode'] = PC.environment_profile(pr['character_mode'], pr['render_mode'])
    return result


def verify_prepared(spec, report, home, current):
    from series import reader_bridge as RB
    from studio import chapter_project_entry as entry
    files = RB.Files([home])

    def raw(ref, label):
        return entry.pin(files, ref, label)

    def read(ref, label):
        return entry.parse(raw(ref, label), label)

    f = spec['factory']
    mode = 'typed-text' if spec['mode'] == 'typed-text' else 'chapter-package'
    selected = choices(f, mode, read)
    out = report['outputs']
    fs = read(out['factory-spec.json'], 'prepared factory')
    profile = fs.get('department_profile')
    need(bool(profile) == (selected is not None) and profile == out.get('department-profile.json'),
         'missing or substituted department profile')
    if selected is not None:
        actual = read(profile, 'pinned department profile')
        need(all(actual.get(k) == v for k,v in selected.items())
             and actual['rates'] == sorted(f['fps']), 'department choices differ from original entry')
        orders = raw(out['department-orders.json'], 'prepared department orders')
        need(entry.digest(orders) == current['department_orders_sha256']
             and report['department_orders_sha256'] == entry.digest(orders),
             'department work orders differ from the current factory')
        from studio import department_stage_requests as DS
        prepared=entry.parse(orders,'department orders')
        expected=[]
        if prepared['scenes'] and actual['character_mode']!='supplied':
            from studio import department_stage_bindings as DB
            roster=DB.preview_roster(prepared['scenes'][0],actual)
            for n,request in enumerate(roster['source_requests'].values()):
                ref=out['preview-request-'+str(n)+'.json']
                need(read(ref,'native preview request')==request,'altered preview order')
                expected.append(ref)
        need(fs.get('preview_requests',[])==expected,'missing or changed preview request roster')
        need(report.get('department_stage_setup') == DS.prepare(
             current['project'],home,entry.parse(orders,'department orders'),current['department_orders_sha256']),
             'department stage setup differs from the current factory')
    else:
        need('department-orders.json' not in out and 'department_orders_sha256' not in report
             and 'department_stage_setup' not in report,
             'unbound department orders')
    files.verify()
