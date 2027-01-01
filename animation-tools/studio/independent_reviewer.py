"""Read-only Stage 4 intake for the ordinary studio.

Keep each policy obligation, including approvals with their own work orders.
A group describes the exact decisions to collect. It cannot write verdicts,
waive gates, authorize a provider, or release a film. The studio's existing
signature and live gate checks still apply to every item.
"""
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
    'source-rights', 'chapter-scene-runtime-source-owner', 'scene-runtime-source-owner',
    'chapter-scene-local-metric-owner', 'scene-local-metric-owner',
    'chapter-environment-documentary-owner', 'chapter-scene-prop-intrinsic-owner',
    'scene-prop-geometry-owner', 'supplied-projection-model-owner',
    'supplied-projection-target-owner', 'supplied-background-observed-owner',
    'supplied-background-source-owner', 'optical-calibrated-reference-request-owner',
    'optical-calibrated-view-request-owner', 'optical-calibrated-camera-request-owner',
    'production-optical-frame-attestation-request-owner', 'optical-metric-observation-request-owner',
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
