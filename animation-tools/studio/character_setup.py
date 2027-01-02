"""Project-entry character orders derived from the existing source worker.

The local order digest describes the work that changed. Only the full
source-bound job ID can enter a dispatch intent. Neither grants approval.
"""
from assets import design_dispatch as DD, original_authoring as OA
from assets import scene_design_intent_worker as SI
from motion import worker as W
from plan import story
from series import scene_asset_source as SAS
from studio import character_orders as CO


def typed(text, source_sha256, reading, choices=None, profile=None, *, rates=None):
    from studio import design_work_inputs as D
    profile = D.character_profile(profile)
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

    production = None
    if profile is not None:
        W.require(type(profile) is dict and set(profile) in
                  ({'model','canvas'}, {'production'}, {'model','canvas','production'}),
                  'design profile must supply only model and canvas or an explicit production profile')
        if 'production' in profile:
            production = profile['production']
            W.require(type(production) is dict, 'explicit character production profile required')
    work = CO.typed(bindings, orders, production, rates)
    dispatch = None
    if not orders:
        questions.append(dict(question='Which characters appear in this source?'))
    elif profile is not None and 'model' in profile:
        intent = DD.validate_intent(dict(format=DD.INTENT, model=profile['model'], canvas=profile['canvas'],
                                        work_jobs=sorted(x['canonical_job'] for x in bindings.values())))
        # The previous model/canvas-only input still describes a candidate
        # request. It does not select a production profile. Supplied or
        # historical work cannot implicitly request a fresh candidate.
        if authors and not questions and (production is None or production['character_mode']=='native-generated'):
            dispatch = intent
    elif production and production['character_mode'] == 'native-generated':
        questions.append(dict(question='Which pinned model, tool and canvas apply to the design candidates?'))
    result = dict(format='typed-character-setup-1', source_sha256=source_sha256,
                  orders=orders, bindings=bindings, questions=questions, character_work=work,
                  provider_authorized=False, art_approved=False, production_release=False)
    return result, dispatch


def verify_prepared(spec, report, home):
    """Replay the typed roster from the original pinned entry before reuse."""
    from plan import readings as RD
    from series import reader_bridge as RB
    from studio import chapter_project_entry as ENTRY
    files = RB.Files([home])
    f = spec['factory']
    W.require(spec['mode']=='typed-text' and f.get('typed_scene_source_authority') is True,
              'typed character setup requires the exact source authority route')

    def raw(ref, label):
        return ENTRY.pin(files, ref, label)

    def doc(ref, label):
        return RB.parse(raw(ref, label), label)

    src = spec['source']['ref']
    text = raw(src, 'typed story').decode('utf-8')
    pair = spec['reader_pair']
    comparison = RD.compare(text, [raw(pair[k], 'reader '+k) for k in ('first','second')],
                            doc(pair['register'], 'reader register'),
                            review=doc(spec['reading_review'], 'reading review'))
    W.require(not (comparison['disagreements'] or comparison['ungrounded'] or comparison['reading']['unresolved']),
              'character setup requires the current grounded reading')
    inputs = [doc(f[k], k) if k in f else None for k in ('typed_scene_design_choices','typed_scene_design_profile')]
    setup, dispatch = typed(text, src['sha256'], comparison['reading'], *inputs, rates=f['fps'])
    outputs = report['outputs']
    factory = doc(outputs['factory-spec.json'], 'character factory')
    from studio import design_work_inputs as D
    D.verify_report(factory,outputs)
    W.require(factory['source']==dict(format='typed-text',ref=src) and
              all(factory.get(k)==spec.get(k) for k in ('reader_pair','reading_review','reader_attestations','reader_roster','reader_protocol')),
              'source or reader inputs differ from original entry')
    W.require(all(factory.get(k) == f.get(k) for k in
                  ('typed_scene_source_authority','typed_scene_design_profile','typed_scene_design_choices','fps')),
              'character work profile or choices differ from the entry')
    W.require(W.canon(report.get('character_setup')) == W.canon(setup) and
              raw(outputs['character-setup.json'], 'character setup') == ENTRY.PF.canon(setup),
              'missing or changed character work orders')
    name = 'character-dispatch.json'
    W.require(factory.get('typed_scene_design_dispatch') == outputs.get(name) and
              ((dispatch is None and name not in outputs) or
               (dispatch is not None and raw(outputs[name], name) == ENTRY.PF.canon(dispatch))),
              'missing or changed character dispatch')
    from studio import typed_component_requests as TC
    TC.verify_report(setup,dispatch,factory,outputs,home)
    files.verify()
