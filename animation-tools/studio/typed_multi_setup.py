"""Replay the unresolved local work at the advance-story setup boundary.

This report cannot supply a physical plan, runner result or source approval.
"""
from pathlib import Path
from studio import chapter_department_orders as DO, next_metadata as NM
from studio import project_factory as PF, studio_app as APP, typed_plan_bindings as TP

PC,need = NM.PC,NM.PC.need


def layout_missing(home,report,project):
    """Report missing original roots only, after APP.prepared verifies the entry.

    A declaration is not an approved calibration or metric return. Never
    read private outputs or accept roots added after source preparation.
    """
    from studio import typed_layout_inputs as intake, typed_scene_discovery as scenes
    home = Path(home).resolve()
    factory = PC.strict(APP.ref(report['outputs']['factory-spec.json'],home))
    base = PC.strict(APP.ref(report['project'],home))
    roots = [s for s in project['stages'] if 'files' in s]
    need(roots==[s for s in base['stages'] if 'files' in s],
         'source declarations differ from prepared project')
    intake.check_spec(factory)
    refs = intake._refs(factory,home) if intake.FIELD in factory else {}
    expected = {'src-'+intake._label(i):ref for i,ref in refs.items()}
    actual = [s for s in roots if s['id'].startswith('src-'+intake.PREFIX) or any(
        a.get('is','').startswith('exact caller-pinned '+intake.PREFIX)
        for a in s.get('assets',{}).values())]
    need(len(expected)==len(refs)==len(actual) and {s['id'] for s in actual}==set(expected),
         'different or missing prepared layout sources')
    model = dict(path=str(scenes.W.MODEL),sha256=scenes.MODEL_SHA256)
    locked = [s for s in roots if s['id']==scenes.MODEL or model['path'] in s['files']
              or any(a.get('sha256')==model['sha256'] for a in s.get('assets',{}).values())]
    need(not locked or (len(locked)==1 and locked[0]['id']==scenes.MODEL),
         'ambiguous or substituted original segment model')
    if locked:
        expected[scenes.MODEL] = model
    for stage in actual+locked:
        sid = stage['id']
        ref = expected[sid]
        path = ref['path']
        dept = 'motion' if sid==scenes.MODEL else 'layout'
        need(stage==dict(id=sid,department=dept,kind='data',files=[path],
                         assets={path:{'sha256':ref['sha256'],'is':'exact caller-pinned '+sid[4:]}}),
             'changed local layout or locked model declaration')
        PF.ref_bytes(ref,home,sid,capture=False)
    return [name for name,rows in ((intake.FIELD,actual),(scenes.MODEL,locked)) if not rows]


def _held(rows):
    plan, = [r for r in rows if r['role']=='plan']
    need(plan['status']=='WAIT_LOCAL_PLAN' and plan['proposal'] is None
         and 'proposals' not in plan and TP.TL.OP.MODE in plan['missing']
         and plan.get('local_work') and plan['execution_authorized'] is False
         and plan['provider_authorized'] is plan['media_authorized'] is plan['production_release'] is False,
         'expected unresolved source-local plan and exact procurement requests')
    return plan


def prepare(home,report,orders,result):
    """Replay a composed setup only, before storing a new pinned project."""
    home = Path(home).resolve()
    project,scope = result['project'],result['scope']
    refs = report['outputs']
    need(result['prior_project_sha256']==report['project']['sha256']
         and result['prior_scope_sha256']==refs['production-scope.json']['sha256']
         and result['project_sha256']==scope['project_sha256']==PC.digest(project)
         and result['scope_sha256']==PC.digest(scope)
         and result['limit_reached'] is result['execution_authorized'] is result['media_authorized']
         is result['release_authorized'] is False, 'incomplete or foreign setup closure')
    need(TP.FIELD not in scope and set(TP.GLOBAL).isdisjoint(scope['bindings'])
         and scope['source_mode']=='typed-text' and scope['sound_mode']=='procedural'
         and scope['source_sha256']==report['source']['sha256'],
         'original separate worlds required without singleton or preselected local bindings')

    plan = _held(result['remaining'])
    work = plan['local_work']
    scenes,local = orders['scenes'],work['scenes']
    profile = PC.strict(APP.ref(refs['department-profile.json'],home))
    need(len(scenes)==len(local)==len(plan['local_plans'])>1
         and all(profile[k]==scope[k] for k in DO.CHOICES)
         and profile['plan_scope_sha256']==work['diagnostic_join_sha256']
         and work['production_blocking'] is True and work['execution_authorized'] is False
         and work['release_authorized'] is work['provider_authorized'] is work['media_authorized'] is False,
         'incomplete local work or foreign editorial join')
    actors = project['character_order_scope']['actors']
    need(sorted({a for scene in scenes for a in scene['actors']})==sorted(actors)==sorted(scope['cast']),
         'incomplete original scene cast')
    for scene,request,info in zip(scenes,local,plan['local_plans']):
        TP._match_scene(request,scene,profile)
        need(PC.canon(info)==PC.canon({k:request[k] for k in TP.INFO})
             and request['source_units']==scene['source_units']
             and request['actor_jobs']==[actors[a]['canonical_job'] for a in scene['actors']],
             'different local plan, source units or canonical actor jobs')

    factory = PC.strict(APP.ref(refs['factory-spec.json'],home))
    source = factory['source']
    need(source['format']=='typed-text' and source['ref']['sha256']==scope['source_sha256']
         and factory['department_profile']==refs['department-profile.json'],
         'changed factory source or profile')
    text,chapter = PF.source_text(APP.ref(source['ref'],home),'typed-text')
    compared = PC.strict(APP.ref(refs['comparison.json'],home))
    need(chapter is None and PC.canon(orders)==PC.canon(DO.prepare(text,compared,profile))
         and PF.canon(orders)==APP.ref(refs['department-orders.json'],home)
         and report['department_orders_sha256']==refs['department-orders.json']['sha256'],
         'different original department orders')

    # Reopen both readings and derive every dependency, clock and cut
    # independently of the supplied row, retaining all actual holds.
    current = NM.propose(PC.canon(project),PC.canon(scope),result['scope_sha256'],home)
    expected = _held(current['roles'])
    need(PC.canon(plan)==PC.canon(expected),'changed local requests or planning hold')
    return dict(expected,layout_missing=layout_missing(home,report,project))
