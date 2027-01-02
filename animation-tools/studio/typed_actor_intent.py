"""Derived actor intent for the contract audit only.

The signed records remain the only owner evidence. The derived role has
no stage, source ID, dispatch format, model, canvas or provider authority.
"""
from copy import deepcopy

from studio import typed_actor_views as V

TA,PC,need = V.TA,V.PC,V.need
OA,auth = TA.OA,TA.A.auth
PREFIX = 'design-dispatch-intent@'
FORMAT = 'typed-actor-intent-view-1'


def derive(views,cast,work,design,dispatch,pins,originals):
    """Pure replay on Note 18 views. This check grants no live evidence."""
    roles = design['roles']
    left,right = TA.SI.MODE,roles['original_intent']
    need(left!=right and type(originals) is dict and originals.keys()=={left,right}
         and all(type(d) is dict for d in originals.values()),'two distinct current owner records required')
    scene,planned = originals[left],originals[right]
    sp = V._pin(pins,left,OA.KIND,scene)
    pp = V._pin(pins,right,OA.KIND,planned)
    wp = V._pin(pins,TA.SAS.WORK,TA.SAS.WORK,work)
    did, = [i for i,p in pins.items() if p['kind']==V.SD.DJ.KIND]
    dp = V._pin(pins,did,V.SD.DJ.KIND,design)
    raw = V._pin(pins,roles['source'],'data')
    source = V._pin(pins,TA.SAS.SOURCE,TA.SAS.SOURCE)
    context = V._pin(pins,roles['source_record'],TA.SAS.OS.KIND)
    plan = V._pin(pins,roles['plan'],'plan-2')
    subjects = OA.scene_validate(scene,work,auth(raw),auth(source),auth(wp))
    need(PC.canon(planned)==PC.canon(dict(format=OA.FORMAT,source=auth(raw),plan=auth(plan),
         source_record=auth(context),subjects=scene['subjects'])), 'owner records disagree')
    need(cast and set(views)==set(cast)=={i for i,s in subjects.items() if s['kind']=='character'}
         and V.DD.validate_intent(dispatch)['work_jobs']==sorted(o['canonical_job'] for o in cast.values()),
         'incomplete cast or different source selection')
    result = {}
    for who,order in cast.items():
        v = views[who]
        job,state = V.CB._order(order,work,design,True)
        author = job['requirements']['original_authoring']
        for name in ('scene_owner','plan_owner','scene_work','plan_work','source','plan',
                     'scene_source','plan_source','dispatch_source'):
            V.SP.exact_pin(pins,v.get(name))
        origin = V._pin(pins,v['dispatch_source']['id'],'data',dispatch)
        need(v['format']==V.FORMAT and v['source_entity']==who and v['actor']==order['subject']['asset_actor']
             and v['plan_sha256']==design['plan_sha256'] and design['dispatch_authorized'] is False
             and v['state']==state and v['order_sha256']==order['order_sha256']
             and v['scene_job']==order['canonical_job'] and v['dispatch_source']==origin
             and v['scene_work']==wp and v['plan_work']==dp and v['source']==raw
             and v['scene_owner']==sp and v['plan_owner']==pp and v['plan']==plan
             and v['scene_source']==source and v['plan_source']==context
             and author['intent']==auth(pp) and PC.canon(author['subject'])==PC.canon(subjects[who])
             and v['execution_authorized'] is v['provider_authorized'] is v['production_release'] is False,
             'stale or foreign actor, job or authorization')
        # Only the existing check ever receives a dispatch-shaped dictionary.
        # Do not return or register it as a source, even for a cast of one.
        local = V.CB.actor_intent(dict(dispatch,work_jobs=[v['plan_job']]),job['job_id'])
        result[PREFIX+who] = dict(format=FORMAT,view=who,derived=True,evidence=[],
            scene_owner=sp,plan_owner=pp,scene_work=wp,plan_work=dp,dispatch_source=origin,
            scene_job=v['scene_job'],work_jobs=local['work_jobs'],order_sha256=v['order_sha256'],
            owner_evidence=False,dispatch_authorized=False,execution_authorized=False,
            provider_authorized=False,production_release=False)
    return deepcopy(result)


def verify(roles,*args):
    """Refuse any edited or stale audit result against the current inputs."""
    need(PC.canon(roles)==PC.canon(derive(*args)), 'changed or stale derived actor intent')
    return True
