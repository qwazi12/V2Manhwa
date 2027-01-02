"""Plan local work from the original typed source, without a global physical plan.

The same scene jobs feed layout intake and scene_metric_work. A documentary
request does not imply a registered metric return, actor adoption or approval.
Only the existing continue-scene planners can propose downstream stages.
"""
from pathlib import Path

from plan import story_scene_jobs as J, story_scene_join as JOIN
from series import scene_asset_source as SAS
from studio import character_stage_requests as CSR, department_stage_requests as DS
from studio import design_work_inputs as DWI, typed_design_requests as TD
from studio import typed_metric_requests as TM, typed_plan_bindings as TP

PC,SP,need = TP.PC,TP.SP,TP.need
FORMAT = 'typed-multi-scene-procurement-1'


def _source(project,scope,home):
    raw = PC.canon(project)
    if PC.sha(raw)!=scope['project_sha256']:
        raw = TP.TS.PF.canon(project)
    PC.scope_data(PC.canon(scope),PC.digest(scope),raw,project)
    need(scope['source_mode']=='typed-text' and scope['character_mode']=='native-generated'
         and scope['audio_mode']=='wordless' and scope['render_mode']=='ordinary-prop'
         and scope['rates']==list(TP.SA.RATES) and not set(TP.GLOBAL).intersection(scope['bindings']),
         'separate original local plans required, no singleton substitution')
    graph = PC.project_structure(project,TP.RUN.PL.POLICY,PC.ROOT,home)
    by,out,_,_,selected,guards = graph
    mapped = [s for ids in scope['bindings'].values() for s in ids]+scope['auxiliary']
    local = TP.validate_shape(scope,project)
    need(len(mapped)==len(set(mapped)) and set(mapped)|local==set(by),
         'duplicate or unmapped stage in local planning scope')
    need(not any(s.get('run',[None])[-1] in ('compile-plan','original-source') for s in by.values()),
         'a global typed plan cannot supply local worlds')
    original,reading = TP._documents(project,home,graph,scope)
    need(TP.SA.requires_scene_assembly(reading),'single-world planning belongs to the ordinary compiler')
    assembly = TP.SA.compile(original,reading,rates=scope['rates'])
    need(len(assembly['scenes'])>1,'multiple resolved source-local scenes required')
    roster = J.compile(original,reading,assembly)
    join = JOIN.compile(original,reading,assembly,roster)
    profile = PC.strict(DWI._root(by,out,home,DS.ROOTS['department-work-profile']))
    DS.DW.profile(profile,original,reading,join['join_sha256'])
    need(all(profile[k]==scope[k] for k in DS.DO.CHOICES),'different original department profile')
    _,pending = DS._source_graph(project,home,profile,graph)
    need(not pending and {*DS.TYPED[:-1],TP.RUN.DEPARTMENT_ROSTER_MODE}<=set(scope['auxiliary']),
         'current draft source assembly, jobs, editorial join and departments required')
    TD._chain(by)
    work = CSR._current(scope,project['character_order_scope'])
    need(not CSR._typed(project,home,work,by,out,selected,guards),
         'incomplete original design work')
    source = SAS.source_scope(original,reading,scope['source_sha256'])
    design = SAS.design_jobs(source)
    actors = {j['subject']['source_entity']:j['job_id'] for j in design
              if j['subject']['kind']=='character'}
    need(actors=={k:v['canonical_job'] for k,v in work['actors'].items()},
         'changed design job or cast')
    return graph,assembly,roster,join,source,design,original,reading


def _orders(assembly,roster,join,design):
    # Project the existing jobs, never allocate a replacement ID or invent
    # a rig, location, pose, surface, measurement, transition or source pin.
    jobs = {j['subject']['source_entity']:j['job_id'] for j in design}
    orders = []
    for scene,job in zip(assembly['scenes'],roster['scenes']):
        local = TP._info(scene)
        need(local['scene']==job['scene'] and local['actors']==job['actor_ids']
             and local['location']==job['location'] and local['source_plan_sha256']==job['plan_sha256']
             and job['metric_request']['semantic_plan_sha256']==job['plan_sha256'],
             'different source job, actor selection or metric plan')
        orders.append(dict(**local,scene_job_sha256=job['job_sha256'],
                           source_units=job['source_units'],source_events=job['source_events'],
                           location_design_job=jobs[job['location']],
                           actor_jobs=[jobs[a] for a in job['actor_ids']],
                           prop_jobs=[jobs[i] for i in job['prop_ids']],
                           metric_request=job['metric_request'],
                           dependencies=[r for r in roster['jobs'] if r['scene']==job['scene']]))
    return dict(format=FORMAT,assembly_sha256=assembly['assembly_sha256'],clock=assembly['clock'],
                diagnostic_join_sha256=join['join_sha256'],scenes=orders,holds=roster['holds'],
                cuts=[{k:x[k] for k in ('from_scene','to_scene','native_tick','holds','disposition')}
                      for x in join['cuts']],production_blocking=True,execution_authorized=False,
                provider_authorized=False,media_authorized=False,release_authorized=False)


def plan(project,scope,home,*,inputs=None,current_pins=None,manifest=None):
    """Static preparation or one exact continuation, never a runner result.

    Inputs, if supplied, have already been decoded by SP.decode_request.
    The evidence must belong to this complete source roster, including on
    the earlier actor/intrinsic path which has no local metric returns yet.
    """
    home = Path(home).resolve()
    need((inputs is None)==(current_pins is None),'exact continuation metadata and pins required together')
    graph,assembly,roster,join,source,design,original,reading = _source(project,scope,home)
    result = _orders(assembly,roster,join,design)
    if TP.FIELD in scope:
        TP.verify_scope(project,scope,home,graph,manifest=manifest)
    else:
        need(not any(o['kind']==TP.TL.OP.KIND for v in graph[1].values() for o in v),
             'unbound ordinary plan cannot replace a missing scene')
    if inputs is None:
        return result
    need(manifest is None,'supplied metadata cannot replace a live signed runner handoff')
    if 'source_work' in inputs:
        _,work = SP.document(inputs['source_work'],SAS.WORK,current_pins)
        need(work['source']['sha256']==scope['source_sha256'] and work['jobs']==design,
             'different source or design roster')
        for field,value in (('normalized',original),('reading',reading)):
            need(work[field]['sha256']==TP.W.sha(TP.W.canon(value,ascii=False)+b'\n'),
                 'changed normalized source or reader evidence')
        if set(inputs)==TM.FIELDS:
            from studio import typed_single_design as SD
            _,authority = SP.document(inputs['source_authority'],SAS.SOURCE,current_pins)
            need(authority['authority']==SD.MULTI and authority['source_scope']==source,
                 'wrong multi-scene source authority')
    if 'metric_work' in inputs and inputs['metric_work'] is not None:
        _,work = SP.document(inputs['metric_work'],SP.M.KIND,current_pins)
        need(work['raw_source']['sha256']==scope['source_sha256']
             and work['assembly_sha256']==result['assembly_sha256'] and work['clock']==result['clock']
             and len(work['scenes'])==len(result['scenes']), 'foreign metric work or editorial clock')
        for w,r in zip(work['scenes'],result['scenes']):
            need(all(w[k]==r[k] for k in ('scene','scene_job_sha256','source_plan_sha256',
                 'location_design_job','source_units','source_events','global_frames','native_range','metric_request'))
                 and w['source_location']==r['location']
                 and [a['source_work_job'] for a in w['actor_intrinsics']]==r['actor_jobs']
                 and [a['source_work_job'] for a in w['prop_intrinsics']]==r['prop_jobs'],
                 'changed scene order, location, assets, measurements or source plan')
    continuation = TP.advance(project,home,inputs,current_pins,scope=scope)
    need(continuation['can_execute'] is continuation['production_release'] is False,
         'unexpected execution or production authority')
    return dict(result,continuation=continuation)


def enrich(project,scope,home,rows,*,manifest=None):
    """Attach once, in the multi-location branch after TP.enrich.

    A draft order is never a proposal to run the single-world compiler.
    Other profiles, incomplete setup and original review holds stay intact.
    """
    if (scope.get('source_mode')!='typed-text' or scope.get('character_mode')!='native-generated'
            or scope.get('audio_mode')!='wordless' or scope.get('render_mode')!='ordinary-prop'
            or scope.get('rates')!=list(TP.SA.RATES) or TD.JOB not in scope.get('auxiliary',())
            or 'department-work-profile' not in scope['bindings']):
        return rows
    row, = [r for r in rows if r['role']=='plan']
    need(row['proposal'] is None and len(row['local_plans'])>1,'expected separate held local plans')
    work = plan(project,scope,home,manifest=manifest)
    need([{k:r[k] for k in TP.INFO} for r in row['local_plans']]==
         [{k:r[k] for k in TP.INFO} for r in work['scenes']],'changed local projection')
    return [dict(r,local_work=work) if r is row else r for r in rows]
