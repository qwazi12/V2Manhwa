"""Project-entry character orders derived from the existing source worker.

The local order digest describes the work that changed. Only the full
source-bound job ID can enter a dispatch intent. Neither grants approval.
"""
from assets import design_dispatch as DD, original_authoring as OA
from assets import scene_design_intent_worker as SI
from motion import worker as W
from plan import story
from series import scene_asset_source as SAS


def typed(text, source_sha256, reading, choices=None, profile=None):
    source = story.text_source(text, 'typed story')
    scope = SAS.source_scope(source, reading, source_sha256)
    jobs = SAS.design_jobs(scope)
    subjects = [j['subject'] for j in jobs]
    authors = {}
    if choices is not None:
        W.require(type(choices) is dict and set(choices) == {'format', 'source_sha256', 'subjects'}
                  and choices['format'] == SI.CHOICES and choices['source_sha256'] == source_sha256,
                  'exact typed creative choices for this source required')
        # Use the same subject validator as OA.scene_validate. Registered
        # pins, signatures and authority are checked later by SI.derive.
        roster = {key: [dict(id=s['source_entity']) for s in subjects if s['kind'] == kind]
                  for key, kind in [('characters', 'character'), ('places', 'location'), ('props', 'prop')]}
        ref = dict(sha256=source_sha256)
        candidate = dict(format=OA.FORMAT, source=ref, source_record=None, plan=None,
                         subjects=choices['subjects'])
        authors = OA.validate(candidate, roster, ref, None)

    questions, orders, bindings = [], {}, {}
    for job in jobs:
        subject = job['subject']
        if subject['kind'] != 'character':
            continue
        who = subject['source_entity']
        # Exclude the canonical ID salted by the entire source. A change
        # to a different subject must not rewrite this actor's requirements.
        local = {k: job[k] for k in ('source_identity', 'source_mentions', 'source_events',
                                     'source_state_assertions', 'source_traits', 'source_marks',
                                     'requirements')}
        if authors:
            local['choices'] = {k: v for k, v in authors[who].items() if k != 'canonical_entity'}
        else:
            questions.append(dict(subject=who, question='What approved style, height, palette, '
                                  'costume, hair and state apply to this character?'))
        unknown = job['requirements']['unmapped_source_expression_events']
        if unknown:
            questions.append(dict(subject=who, events=unknown,
                                  question='Which expression is supported by these source events?'))
        orders[who] = dict(local, order_sha256=W.sha(W.canon(local)))
        bindings[who] = dict(canonical_job=job['job_id'], subject=subject, holds=job['holds'])

    dispatch = None
    if not orders:
        questions.append(dict(question='Which characters appear in this source?'))
    elif profile is not None:
        W.require(type(profile) is dict and set(profile) == {'model', 'canvas'},
                  'design profile must supply only the model and canvas')
        intent = DD.validate_intent(dict(format=DD.INTENT, **profile,
                                        work_jobs=sorted(x['canonical_job'] for x in bindings.values())))
        if authors and not questions:
            dispatch = intent
    result = dict(format='typed-character-setup-1', source_sha256=source_sha256,
                  orders=orders, bindings=bindings, questions=questions,
                  provider_authorized=False, art_approved=False, production_release=False)
    return result, dispatch
