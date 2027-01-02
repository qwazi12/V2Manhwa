"""Compare already validated shared return rows to the original cast.

Only a metadata cross-check. Retain DAJ-01, all current return witnesses,
the pack check and the separate measurement and design approvals.
"""
from studio import character_batch_requests as batch, production_contract as PC
from studio import scene_pipeline_requests as SP, typed_design_requests as TD

need = PC.need


def verify(actors,cast,authors,jobs,owner_pin):
    """Call after _complete and source_actors, for declarations and packet replay."""
    owner = SP.pin_shape(owner_pin,TD.OA.KIND)
    need(owner['id']==TD.SI.MODE and [p for p in jobs['references'] if p['kind']==TD.OA.KIND]==[owner],
         'different source author for the shared actor jobs')
    need(cast and set(cast)==set(authors)
         and [a['source_entity'] for a in actors]==sorted(cast),
         'missing, repeated or foreign actor in the shared return')
    rows = {j['id']:j for j in jobs['jobs']}
    need(len(rows)==len(jobs['jobs']),'duplicate shared design job')
    for actor in actors:
        who = actor['source_entity']
        work,author = cast[who],authors[who]
        subject = work['subject']
        expected = batch._roles(work['requirements'])
        need(expected and len(expected)==len(set(expected)) and sorted(actor['jobs'])==sorted(expected)
             and actor['work_job']==work['job_id'] and actor['state']==author['state']
             and actor['actor']==subject['asset_actor']
             and actor['canonical_entity']==subject['canonical_entity']==author['canonical_entity'],
             'actor, state or exact view roster differs from original design work')
        # The source-first dispatch binds every view to the very same mentions,
        # requirement set and owner choices. Rehashing a foreign row cannot
        # make it part of this actor's evidence.
        digest = PC.digest(dict(requirements=work['requirements'],owner=owner,subject=author))
        for role,i in actor['jobs'].items():
            row = rows.pop(i,None)
            need(row and row['subject']==dict(plan_subject=who,canonical_entity=actor['canonical_entity'],
                                              kind='character')
                 and row['role']==role and row['work_job']==work['job_id'] and row['state']==author['state']
                 and row['requirements_sha256']==digest
                 and PC.canon(row['source_spans'])==PC.canon(work['source_mentions']),
                 'foreign, repeated or detached actor view')
    need(not rows,'unassigned job in the shared actor return')
    return True
