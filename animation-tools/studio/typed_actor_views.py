"""Read-only actor views of an already checked original cast acquisition.

Only checked(), called after the signed provider journal and return replay,
may supply these records to the runner. No order, attempt, witness or
authorization is issued here. Recompute every view from current metadata.
"""
from copy import deepcopy

from studio import character_batch_requests as CB, typed_actor_membership as membership
from studio import typed_actor_requests as TA, typed_single_design as SD

PC, DD, SP, TD, TR = TA.PC, TA.DD, TA.SP, TA.TD, TA.TR
need = PC.need
FORMAT = 'typed-cast-actor-view-1'


def _pin(pins,i,kind,doc=None):
    need(i in pins and SP.pin_shape(pins[i],kind)['id']==i, 'missing or foreign '+kind)
    p = pins[i]
    if doc is not None:
        need(p['sha256']==PC.sha(TA.W.canon(doc)+b'\n'), 'stale '+kind+' document')
    return p


def derive(work,design,orders,jobs,pack,pins,dispatch):
    """Pure identity replay. This never certifies settlement or a signed plan."""
    roles = design['roles']
    design_id, = [i for i,p in pins.items() if p['kind']==SD.DJ.KIND]
    reviewed = _pin(pins,design_id,SD.DJ.KIND,design)
    scene = _pin(pins,TA.SAS.WORK,TA.SAS.WORK,work)
    original = _pin(pins,TA.SAS.SOURCE,TA.SAS.SOURCE)
    owner = _pin(pins,TA.SI.MODE,TA.OA.KIND)
    planned = _pin(pins,roles['original_intent'],TA.OA.KIND)
    context = _pin(pins,roles['source_record'],TA.SAS.OS.KIND)
    plan = _pin(pins,roles['plan'],'plan-2')
    source = _pin(pins,roles['source'],'data')
    intent = _pin(pins,jobs['intent']['id'],'data',dispatch)
    required = [scene,original,owner,reviewed,planned,context,plan,source,intent]
    need(len({p['id'] for p in required})==len(required)
         and work['source_authority']==original and work['source']==source
         and jobs['work_order']==scene and jobs['intent']==intent
         and design['source_mode']=='typed-text' and design['dispatch_authorized'] is False
         and PC.hash_ok(design['plan_sha256'])
         and all([x for x in design['inputs'] if x['id']==p['id']]==[TA.A.auth(p)]
                 for p in (source,planned,context,plan)), 'missing separate source and owner records')
    actors = TA._complete(jobs,pack,pins)
    cast = orders['actors']
    by_actor = {j['scope']['plan_subject']:j for j in design['jobs'] if j['scope']['kind']=='character'}
    need(len(by_actor)==sum(j['scope']['kind']=='character' for j in design['jobs'])
         and set(by_actor)==set(cast) and orders['source_mode']=='typed-text',
         'missing or repeated plan actor')
    authors = {k:j['requirements']['original_authoring'] for k,j in by_actor.items()}
    need(all(a['intent']==TA.A.auth(planned) and a['subject']['plan_subject']==k
             for k,a in authors.items()),'foreign plan author')
    source_cast,subjects = TA.A.source_actors(work,dict(subjects=[a['subject'] for a in authors.values()]))
    membership.verify(actors,source_cast,subjects,jobs,owner)
    need(DD.validate_intent(dispatch)['work_jobs']==sorted(x['canonical_job'] for x in cast.values())
         and jobs['model']==dispatch['model'] and all(j['canvas']==dispatch['canvas'] for j in jobs['jobs']),
         'cast dispatch does not exactly match the approved job scope')
    raws = {item['job']:item['raw'] for item in pack['items']}
    used = set()
    result = {}
    for actor in actors:
        who = actor['source_entity']
        order = cast[who]
        job,state = CB._order(order,work,design,True)
        # Rebuild the plan-side recipe solely to check the one-to-one
        # correspondence. The selected job IDs in the ledger are immutable.
        local = CB.actor_intent(dict(dispatch,work_jobs=[job['job_id']]),job['job_id'])
        recipe = DD.recipe(design,reviewed,local,intent,[source,planned])
        exact = CB._jobs(recipe,order['subject'],False,job['job_id'],state)
        rows = {j['role']:j for j in recipe['jobs']}
        need(len(rows)==len(exact) and rows.keys()==actor['jobs'].keys()
             and job==by_actor[who] and state==actor['state']
             and all(j['state']==state for j in rows.values()),
             'plan and shared job roster differ')
        selected = sorted(actor['jobs'].values())
        raw = [raws[j] for j in selected]
        need(len(selected)==len(set(selected)) and used.isdisjoint(selected),
             'missing or overlapping actor slice')
        used.update(selected)
        pairs = {j:rows[role]['id'] for role,j in actor['jobs'].items()}
        result[who] = dict(format=FORMAT,source_entity=who,actor=actor['actor'],state=state,
            shared_job_set=pins[TD.JOB],shared_pack=pins[TR.PACK],batch=pins[TR.BATCH],
            scene_source=original,scene_work=scene,scene_owner=owner,scene_job=actor['work_job'],
            source=source,plan_source=context,plan_owner=planned,plan_work=reviewed,plan_job=job['job_id'],
            plan=plan,plan_sha256=design['plan_sha256'],order_sha256=order['order_sha256'],
            dispatch_source=intent,jobs=selected,raw=raw,plan_jobs=pairs,
            execution_authorized=False,provider_authorized=False,production_release=False)
    need(used==set(raws)=={j['id'] for j in jobs['jobs']} and
         len({r['id'] for r in raws.values()})==len(used),'missing or reused raw return')
    return deepcopy(result)


def verify(views,*args):
    need(PC.canon(views)==PC.canon(derive(*args)),'stale, substituted or dispatching actor view')
    return True


def checked(m,project,jobs,pack,covered):
    """Join a journal-checked attempt to current independently approved plan work.

    A multi-location story has no approved global design plan. Never
    manufacture a singleton view for it.
    """
    from manifest import Manifest
    from studio import signer as SG
    need(type(m) is Manifest and m.trust==SG.PINNED.resolve()
         and m.project==project['name'] and m.source_ok(),'current registered source required')
    source = TA.RI.metadata(m,TA.RI.current(m,TA.SAS.SOURCE,TA.SAS.SOURCE))
    TD.require_source_cast(m,project)
    if source['authority']==SD.MULTI:
        return {}
    need(source['authority']==SD.SINGLE,'unsupported design scope')
    pins = {i:TA.CEL.pin(a) for i,a in m.d['artifacts'].items() if a['kind']!='code'}
    def current(i,kind):
        return TA.RI.metadata(m,TA.RI.current(m,i,kind))
    design_id, = [i for i,p in pins.items() if p['kind']==SD.DJ.KIND]
    work = current(TA.SAS.WORK,TA.SAS.WORK)
    design = current(design_id,SD.DJ.KIND)
    owner = current(TA.SI.MODE,TA.OA.KIND)
    dispatch = current(jobs['intent']['id'],'data')
    need(work['source_event']==source['source_event']==m.d['source']['event']
         and work['jobs']==TA.SAS.design_jobs(source['source_scope'])
         and DD.scene_recipe(work,pins[TA.SAS.WORK],owner,pins[TA.SI.MODE],work['source'],
                             dispatch,jobs['intent'])==jobs,
         'wrong original or mismatched source-authorized cast order')
    home = TD._home({s['id']:s for s in project['stages']})
    scope = TA.runtime_scope(project,home)
    orders = TA.CSR._current(scope,project['character_order_scope'])
    views = derive(work,design,orders,jobs,pack,pins,dispatch)
    need({k:v['jobs'] for k,v in views.items()}==covered
         and Manifest(m.path,project=m.project,trust=m.trust).d==m.d,
         'actor assignments differ from the settled cast or current source')
    return views
