"""Read-only Stage 4 intake for the ordinary studio.

Keep each policy obligation, including approvals with their own work orders.
A group describes the exact decisions to collect. It cannot write verdicts,
waive gates, authorize a provider, or release a film. The studio's existing
signature and live gate checks still apply to every item.
"""
from types import MappingProxyType

from studio import policy, signer as SG
from studio.manifest import gates_for
from studio.reader_attestation import principal_identity, signed
from studio.reader_commit_reveal import moment, now
from film import semantic_manual_review as SEM

RULES = 'independent-review-1'
START, DESIGN, FINISH = 'project-start', 'series-design', 'finished-film'
REVIEW = 'independent-review'

# This is a presentation mapping, never permission for future work. In
# particular neither playback nor a budget can cover publication or overage.
_DESIGN = {
    'chapter-scene-actor-intrinsic-owner', 'chapter-scene-design-intent-owner',
    'performance-reference-intent', 'performance-reference-owner',
    'c2-design-owner', 'c2-sheet-owner', 'original-design-authority',
    'multiview-component-owner', 'design',
}
_FINISH = {'playback', 'production-optical-final-owner', 'bloodshot-art'}
_START = {
    'provider-spending-envelope', 'provider-request-input',
    'source-rights', 'chapter-scene-runtime-source-owner', 'scene-runtime-source-owner',
    'chapter-scene-local-metric-owner', 'scene-local-metric-owner',
    'chapter-environment-documentary-owner', 'chapter-scene-prop-intrinsic-owner',
    'scene-prop-geometry-owner', 'supplied-projection-model-owner',
    'supplied-projection-target-owner', 'supplied-background-observed-owner',
    'supplied-background-source-owner', 'optical-calibrated-reference-request-owner',
    'optical-calibrated-view-request-owner', 'optical-calibrated-camera-request-owner',
    'production-optical-frame-attestation-request-owner', 'optical-metric-observation-request-owner',
    'source-shadow-visibility-request-owner',
    'optical-physical-light-request-owner', 'environment-light-authoring-owner',
    'grounded-turn-force-owner', 'ordinary-prop-master-owner', 'historical-env-prior-owner',
    'historical-env-current-owner', 'prop-render-owner', 'aperture-kinematic-owner',
    'grounded-jump-force-owner', 'grounded-jump-calibration-owner', 'native-turn-calibration-owner',
    'environment-intent-owner', 'layout-authoring-owner', 'production-optical-delivery-owner',
    'production-optical-source-owner', 'production-optical-execution-owner', 'preview-technical-owner',
    'bloodshot-execute', 'render', 'master-mux', 'preview-render', 'art-dispatch',
    'production-optical-admission-owner', 'production-optical-master-owner', 'optical-mask-delivery-owner',
    'ordinary-auxiliary-authority', 'environment-art-owner', 'calibrated-view-delivery-owner',
    'adaptive-metric-owner',
}


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def _exact(value, keys):
    require(type(value) is dict and set(value) == set(keys.split()), 'missing or unexpected review fields')


def _digest(value):
    require(type(value) is str and len(value) == 64 and all(x in '0123456789abcdef' for x in value),
            'expected an exact SHA-256 digest')
    return value


def _pin(p):
    _exact(p, 'id kind version fp sha256')
    require(all(type(p[k]) is str and p[k].strip() for k in ('id', 'kind'))
            and type(p['version']) is int and p['version'] > 0, 'invalid artifact pin')
    _digest(p['sha256'])
    _digest(p['fp'])
    return dict(p)


def routes():
    """Account for all policy roles, including conditional, embedded gates."""
    groups = {START: _START, DESIGN: _DESIGN, FINISH: _FINISH}
    out = {}
    for gate, role in policy.POLICY['human'].items():
        if role == 'reviewer':
            out[gate] = REVIEW
        else:
            matches = [action for action, gates in groups.items() if gate in gates]
            require(role == 'owner' and len(matches) == 1, 'unmapped sign-off ' + gate)
            out[gate] = matches[0]
    return out


def groups(m, conditional=()):
    """List every direct human gate on the current manifest, including holds.

    Conditional decisions outside policy.gates come from their existing
    department requests. A request is bound in full by its digest. The caller
    must rebuild these requests when checking a returned group.
    """
    route = routes()
    records = m.d['artifacts']
    actions = {k: [] for k in (START, DESIGN, FINISH, REVIEW)}
    seen = set()

    def add(pin, gate, version, request=None):
        key = (pin['id'], gate)
        require(key not in seen and gate in route and type(version) is str and version.strip(),
                'duplicate or unknown human gate')
        seen.add(key)
        item = dict(artifact=pin, gate=gate, rule_version=version, role=policy.POLICY['human'][gate])
        if request is not None:
            item['request_sha256'] = _digest(request)
        actions[route[gate]].append(item)

    for i, a in sorted(records.items()):
        require(a['id'] == i, 'foreign manifest identity')
        gates, error = gates_for(policy.POLICY, a['kind'])
        require(not error, 'no current policy for ' + a['kind'])
        for gate, version in sorted(gates.items()):
            if gate in route:
                add(_pin(SEM.pin(a)), gate, version)
    for item in conditional:
        _exact(item, 'artifact gate rule_version request_sha256')
        p = _pin(item['artifact'])
        require(p['id'] in records and SEM.pin(records[p['id']]) == p, 'stale conditional sign-off')
        add(p, item['gate'], item['rule_version'], item['request_sha256'])
    source = m.d['source']
    return dict(format=RULES, project=m.project, scope_id=m.d['scope_id'],
                source_event=source['event'], source_scope_sha256=SG.digest(source['scope']),
                actions=actions, routes=route, approved=False, release=False, provider_authorized=False)


def owner_request(m, action, conditional=()):
    """One exact unsigned owner action. Never sign blanks for later artifacts."""
    require(action in (START, DESIGN, FINISH), 'review, publication and overage cannot be grouped here')
    roster = groups(m, conditional)
    items = roster['actions'][action]
    require(items and all(m.d['artifacts'][x['artifact']['id']]['draft'] is False for x in items),
            'empty or draft owner group')
    return dict(format=RULES, project=m.project, action=action, scope_id=roster['scope_id'],
                source_event=roster['source_event'], source_scope_sha256=roster['source_scope_sha256'],
                items=items, release=False, provider_authorized=False)


def _check_stamp(m, phase, body, stamp, role, ledger):
    """Verify one detached statement against the studio's existing trust and replay rules."""
    require(m.trust == SG.PINNED.resolve(), 'reviewer trust must be studio-pinned')
    signed(stamp)
    require(moment(stamp['time']) <= moment(now()), 'future signature')
    facts = SG.facts('independent-review-' + phase, project=m.project, gate=phase,
                     rule_version=RULES, decision='attest', evidence=SG.digest(body),
                     signer=stamp['by'], key_id=stamp['key_id'], event=stamp['event'], time=stamp['time'])
    why = SG.counts(facts, stamp['sig'], m.trust, role, ledger)
    require(not why, why)
    # A generic owner signature is insufficient for the independent role.
    require(SG.verify(facts, stamp['sig'], m.trust, role) == role, 'wrong exact signing role')


def check_owner_group(m, action, expected, stamp, conditional=()):
    """Validate grouped intent only. Each item still goes through its own gate."""
    request = owner_request(m, action, conditional)
    require(SG.canon(request) == SG.canon(expected), 'changed, missing or extra owner item')
    source = m.d['source']
    require((stamp['by'], stamp['key_id']) == (source['by'], source['key_id']),
            'only the source owner may answer a group')
    _check_stamp(m, 'owner-group', request, stamp, 'owner', dict(m.ledger()))
    return dict(action=action, request_sha256=SG.digest(request), items=request['items'],
                individual_gate_replay_required=True, approved=False, release=False, provider_authorized=False)


# Future owner enrollment pins (examiner principal, examiner key fingerprint,
# digest of the complete pre-run commitment) by reviewer principal + key.
# Neither a project nor a reviewer can supply or override this registry.
QUALIFICATIONS = MappingProxyType({})


def _identity(identity):
    _exact(identity, 'principal key_id family model_sha256 session')
    for k in ('principal', 'key_id', 'family', 'session'):
        v = identity[k]
        require(type(v) is str and v.isascii() and principal_identity(v), 'missing model/session identity')
    _digest(identity['model_sha256'])
    return identity['principal'], identity['key_id']


def _separate(a, b):
    require(all(principal_identity(a[k]) != principal_identity(b[k])
                for k in ('principal', 'family', 'session'))
            and a['key_id'] != b['key_id'] and a['model_sha256'] != b['model_sha256'],
            'reviewer must differ from every maker in principal, key, family, model and session')


def _attested(m, phase, packet, who, ledger):
    _exact(packet, 'body signed')
    stamp = signed(packet['signed'])
    require((stamp['by'], stamp['key_id']) == who, 'unexpected signer for ' + phase)
    _check_stamp(m, phase, packet['body'], stamp, 'reviewer', ledger)
    return moment(stamp['time'])


def _qualification(m, reviewer, exam, ledger):
    """Only the examiner sees the planted mistakes and clean examples.

    Verify the signed advance commitment and a separately signed score. No
    answer key, case data or threshold chosen by the maker crosses this API.
    """
    _exact(exam, 'commitment result')
    registered = QUALIFICATIONS.get(_identity(reviewer))
    require(registered is not None, 'no independently pinned reviewer qualification')
    examiner = registered[:2]
    require(principal_identity(examiner[0]) != principal_identity(reviewer['principal'])
            and examiner[1] != reviewer['key_id'], 'self-certified reviewer')
    commitment, result = exam['commitment'], exam['result']
    require(SG.digest(commitment) == registered[2], 'qualification commitment or pass mark changed')
    pre = _attested(m, 'exam-commitment', commitment, examiner, ledger)
    end = _attested(m, 'exam-result', result, examiner, ledger)
    terms, score = commitment['body'], result['body']
    _exact(terms, 'reviewer hidden_set_sha256 planted clean minimum_correct')
    _exact(score, 'commitment_sha256 started planted_correct clean_correct')
    _digest(terms['hidden_set_sha256'])
    require(terms['reviewer'] == {k: v for k, v in reviewer.items() if k != 'session'}
            and score['commitment_sha256'] == registered[2] and pre < moment(score['started']) < end,
            'foreign model or pass mark not fixed before the exam')
    for category in ('planted', 'clean'):
        count, correct = terms[category], score[category + '_correct']
        require(type(count) is int and type(correct) is int and 0 <= correct <= count and count > 0,
                'missing or invalid hidden qualification category')
    minimum = terms['minimum_correct']
    require(type(minimum) is int and 0 < minimum <= score['planted_correct'] + score['clean_correct'],
            'reviewer failed the precommitted qualification')
    return examiner, end


def _route(req):
    from film import scene_global_final_review as final, scene_global_visual_review as visual
    if req['format'] == visual.HUMAN_RULE:
        return visual, 'clip', 'master', 'global-visual-master'
    from studio import typed_preview_review as P
    if req['format'] == P.HUMAN_RULE:
        return P, 'acceptance', 'acceptance', 'preview-acceptance'
    require(req['format'] == final.HUMAN_RULE, 'unsupported independent review work order')
    return final, 'mixed_output', 'decoded', 'global-av-mux-decoded'


def _witness(m, pin, gate):
    from studio import gateset
    version = policy.POLICY['gates'][pin['kind']][gate]
    return gateset.witness_rows(m, pin['id'], pin['version'], pin['fp'], gate, version)


def _current(m, req):
    worker, work, target, gate = _route(req)
    if gate == 'preview-acceptance':
        return worker.current(m,req)
    require(routes().get(worker.HUMAN) == REVIEW and req['approved'] is False and req['release'] is False
            and req['project'] == m.project and req['source_event'] == m.d['source']['event']
            and req['source_scope_sha256'] == SG.digest(m.d['source']['scope']), 'wrong current review scope')
    for field in (work, target, 'source_work'):
        p = _pin(req[field])
        a = m.d['artifacts'].get(p['id'])
        require(a and a['draft'] is False and SEM.pin(a) == p, 'stale review input ' + field)
    require(worker.prior_defect(m, a=m.d['artifacts'][req[target]['id']], req=req) is None,
            'prior signed defect requires a changed retake')
    rows = _witness(m, req[target], gate)
    require(type(rows) is list and len(rows) == 1 and rows[0]['verdict'] == 'PASS'
            and rows[0]['evidence']['kind'] == 'measured' and SG.digest(rows) == req['decoded_witness_sha256'],
            'missing, conflicting or stale independent decoder measurement')


def _payload(req):
    """Positive allowlist only. No maker notes, verdicts or qualifications."""
    _, work, _, gate = _route(req)
    rate, units = req['rate'], []
    require(type(rate) is int and rate in (24, 48, 60) and type(req['frames_n']) is int,
            'wrong review clock')
    for q in req['units']:
        s = q['scope']
        ids = s['frame_ids']
        require(type(ids) is list and ids and all(type(i) is int and 0 <= i < req['frames_n'] for i in ids)
                and ids == sorted(set(ids)) and SG.digest(ids) == q['frame_ids_sha256']
                and SEM.sha(s) == q['scope_sha256'] and q['id'] == s['id']
                and q['rate'] == s['rate'] == rate and s['frames'] == q['frames'] == [ids[0], ids[-1] + 1],
                'missing, stale or malformed review unit')
        # Questions originate in the existing approved work-order compiler.
        unit = dict(id=q['id'], question=q['question'], frames=list(q['frames']), frame_ids=list(ids),
                    frame_ids_sha256=q['frame_ids_sha256'], scope_sha256=q['scope_sha256'])
        if gate == 'preview-acceptance':
            unit['picture'] = _pin(s['picture'])
        if 'samples' in s:
            unit['samples'] = list(s['samples'])
        units.append(unit)
    require(units and len(units) == len({u['id'] for u in units}), 'empty or duplicate review roster')
    return dict(format=RULES, work=_pin(req[work]), approved_plan=_pin(req['source_work']),
                rate=rate, units=units)


def _assignment(m, proof, ledger):
    """Authenticate the assignment before a private technical replay."""
    _exact(proof, 'qualification assignment')
    assignment = proof['assignment']
    body = assignment['body']
    _exact(body, 'reviewer makers qualification_sha256 request_sha256 scope_id expires')
    reviewer = body['reviewer']
    examiner, passed = _qualification(m, reviewer, proof['qualification'], ledger)
    issued = _attested(m, 'assignment', assignment, examiner, ledger)
    require(passed < issued <= moment(now()) < moment(body['expires'])
            and body['scope_id'] == m.d['scope_id']
            and body['qualification_sha256'] == SG.digest(proof['qualification']),
            'stale or foreign assignment')
    require(type(body['makers']) is list and body['makers'], 'missing attested maker roster')
    for maker in body['makers']:
        _identity(maker)
        _separate(reviewer, maker)
        require(principal_identity(examiner[0]) != principal_identity(maker['principal'])
                and examiner[1] != maker['key_id'], 'maker cannot certify its reviewer')
    _digest(body['request_sha256'])
    return body


def _prepare(m, req, proof, ledger):
    body = _assignment(m, proof, ledger)
    require(body['request_sha256'] == SG.digest(req), 'stale or foreign assignment')
    SEM.reviewer_allowed(m, req, *_identity(body['reviewer']))
    _current(m, req)
    return _payload(req)


def review_request(m, req, proof):
    """Pass the current live global review worker's request as req.

    Caller retains proof and the canonical request privately. Only this
    projection goes to the independent session. No provider runs here.
    """
    return _prepare(m, req, proof, dict(m.ledger()))


def check_answer(m, req, proof, reply):
    """Revalidate all pins, signed answers and live evidence before handoff.

    No signature or verdict is manufactured. The ordinary review gate must
    still consume the same evidence, and any signed defect requires retake.
    """
    ledger = dict(m.ledger())
    payload = _prepare(m, req, proof, ledger)
    assignment = proof['assignment']
    reviewer = assignment['body']['reviewer']
    at = _attested(m, 'observations', reply, _identity(reviewer), ledger)
    body = reply['body']
    _exact(body, 'assignment_sha256 payload_sha256 answers')
    require(moment(assignment['signed']['time']) < at < moment(assignment['body']['expires'])
            and body['assignment_sha256'] == SG.digest(assignment)
            and body['payload_sha256'] == SG.digest(payload), 'old review or foreign evidence')
    answers = body['answers']
    require(type(answers) is list and len(answers) == len(req['units']), 'incomplete review answers')
    rows = []
    for q, answer in zip(req['units'], answers):
        _exact(answer, 'frame observation')
        frame, row = answer['frame'], answer['observation']
        require(type(frame) is int and frame in q['scope']['frame_ids'] and row['id'] == q['id'],
                'answer outside exact owed frame or order')
        require(type(row['rate']) is int and type(row['frames']) is list
                and all(type(v) is int for v in row['frames']), 'invalid frame/rate type')
        require(row['verdict'] in ('PASS', 'FAIL'), 'uncertain observation blocks')
        rows.append(row)
    evidence = SEM.validate_observations(req, rows)
    _current(m, req)
    return dict(format=RULES, gate=_route(req)[0].HUMAN, request_sha256=SG.digest(req),
                reply_sha256=SG.digest(reply), evidence_sha256=SG.digest(evidence),
                status='RETAKE_REQUIRED' if any(x['verdict'] == 'FAIL' for x in rows) else 'GATE_REPLAY_REQUIRED',
                approved=False, release=False, provider_authorized=False)


def stage_review(c, m, rec, selected, guards, declared, proof, reply=None, *, retake=None):
    """Enter from an already authorized global visual or mixed review stage.

    Rebuild the roster from the existing live worker on both issuance and
    return. Never accept a reviewer-supplied roster or recorded-only replay.
    """
    require(retake is None or reply is not None, 'Retake without a signed review reply.')
    require(QUALIFICATIONS, 'no independently pinned reviewer qualification')
    from film import scene_global_final_review as final, scene_global_visual_review as visual
    worker = {visual.KIND: visual, final.REVIEW: final}.get(declared['kind'])
    require(worker is not None, 'unsupported global review stage')
    req = worker.request(c, m, rec, selected, guards, declared, recorded=False)
    if reply is None:
        return review_request(m, req, proof)
    from studio import typed_review_retake as TR
    return TR.checked(m, req, proof, reply, reference=retake)
