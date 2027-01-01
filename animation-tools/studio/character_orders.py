"""Expand canonical character obligations for current source jobs.

Role IDs always name the plan's source actor. The separate asset actor and
source-bound design job identify the exact artwork request. No declaration,
candidate, previous chapter or supplied sheet is proof of a current gate.
"""
from dataclasses import asdict

from assets import design_adoption as DA
from motion import worker as W
from studio import native_character_contract as NC, production_contract as PC

PROFILE_FIELDS = frozenset(('audio_mode','sound_mode','character_mode','render_mode','environment_mode'))


def dependencies(role):
    return role.direct + role.ancestors + role.any_direct + role.any_ancestors + role.guard_direct + role.per_request


def _orders(mode, jobs, profile, rates):
    result = dict(format='character-work-orders-1', source_mode=mode, contract=PC.RULES,
                  profile=profile, rates=None, actors={}, roles={}, prerequisites={}, checks={},
                  holds=[], status='HELD', can_execute=False, provider_authorized=False,
                  art_approved=False, production_ready=False, production_release=False)
    actors = result['actors']
    seen = set()
    entities = set()
    prefix = 'chapter-scene-design:' if mode == 'chapter-package' else 'scene-design:'
    for job in jobs:
        subject, token = job['subject'], job['canonical_job']
        actor, entity = subject['source_entity'], subject['canonical_entity']
        PC.need(subject['kind'] == 'character' and PC.ident(actor) and actor not in actors
                and entity not in entities and subject['asset_actor'] == DA.stable_actor(entity),
                'exact distinct source and asset actor identities required')
        PC.need(isinstance(token, str) and token.startswith(prefix) and PC.hash_ok(token[len(prefix):])
                and token not in seen and PC.hash_ok(job['order_sha256']), 'invalid or repeated source character order')
        actors[actor] = job
        seen.add(token)
        entities.add(entity)
    if not actors:
        result['holds'].append('Current source character jobs are missing.')
    if profile is None:
        result['holds'].append('Explicit production profile required for '+', '.join(sorted(PROFILE_FIELDS))+'.')
    else:
        PC.need(type(profile) is dict and set(profile) == PROFILE_FIELDS
                and all(type(value) is str and value.strip() for value in profile.values()),
                'exact explicit production profile required for character work')
    if result['holds']:
        return result
    PC.need(type(rates) in (int, list), 'explicit project rates required for character work')
    result['rates'] = PC.rates_of(dict(fps=rates))
    # requirements selects the native-generated, historical or supplied
    # contract and the actual speech and source dependencies. Do not recreate
    # its role lists or silently substitute a different production profile.
    contract = PC.requirements(source_mode=mode, cast=sorted(actors), rates=result['rates'], **profile)
    selected = {i for i,r in contract.items() if r.department == 'character-design'}
    PC.need(selected, 'no character roles in production contract')
    pending = list(selected)
    included = set()
    while pending:
        i = pending.pop()
        if i not in included:
            included.add(i)
            pending.extend(dependencies(contract[i]))

    from studio import run as RUN
    policy = RUN.PL.POLICY
    poses = NC.pose_slots() if profile['character_mode'] != 'supplied' else ()
    for i, role in contract.items():
        if i not in included:
            continue
        actor = NC.actor_of(i) if i in selected else None
        PC.need(actor is None or actor in actors, 'character role points at a foreign actor')
        pose = None
        if actor is not None:
            for parent in dependencies(role):
                if parent in selected:
                    PC.need(NC.actor_of(parent) in (None,actor), 'character work crosses actor boundaries')
            suffix = i.partition('@')[2]
            if suffix != actor:
                slot = suffix.rsplit(':',1)[1]
                PC.need(slot.isdecimal() and int(slot) < len(poses), 'unknown articulation slot')
                pose = poses[int(slot)]
        # Keep selected parents, guards, ancestors, alternatives and exact
        # multiplicities separate, including all independent pose witnesses.
        record = dict(asdict(role), actor=actor, pose=pose,
                      coordinator=PC.expected_coordinator(i,source_mode=mode,**profile))
        result['roles' if i in selected else 'prerequisites'][i] = record
        for kind, _ in role.kinds:
            if kind in result['checks']:
                continue
            gates = policy['gates'].get(kind,{})
            owed = set(gates) | PC.GATE_FLOOR.get(kind,set())
            result['checks'][kind] = {g:dict(version=gates.get(g), signer=policy['human'].get(g))
                                      for g in sorted(owed)}
    PC.need(set(result['roles']) == selected and {r['actor'] for r in result['roles'].values()
                                                  if r['actor'] is not None} == set(actors),
            'missing character role or source actor')
    result['status'] = 'WORK_ORDERS_ONLY'
    result['holds'].append('Exact stage inputs, independent checks and current approvals are required.')
    # Use the same JSON representation before and after frozen report replay.
    return W.exact_json(W.canon(result), 'character work orders')


def typed(bindings, orders, profile, rates):
    PC.need(set(bindings) == set(orders), 'missing typed character order or binding')
    jobs = []
    for actor, binding in bindings.items():
        order = orders[actor]
        PC.need(binding['subject']['source_entity'] == actor and
                order['order_sha256'] == PC.digest({k:v for k,v in order.items() if k != 'order_sha256'}),
                'stale or foreign typed character order')
        jobs.append(dict(binding, order_sha256=order['order_sha256']))
    return _orders('typed-text', jobs, profile, rates)


def chapter(design_work, profile, rates):
    """Only consume the existing chapter continuation's derived design roster."""
    PC.need(type(design_work) is list, 'chapter design work list required')
    jobs = []
    for item in design_work:
        roles = item['required_roles']
        PC.need(item['provider_authorized'] is False and type(roles) is list and roles
                and len(roles) == len(set(roles)) == item['candidate_request_count']
                and all(type(r) is str and r.strip() for r in roles)
                and type(item['holds']) is list, 'invalid chapter character component roster')
        local = {k:item[k] for k in ('subject','state','source_panels','required_roles','holds')}
        jobs.append(dict(subject=item['subject'], canonical_job=item['canonical_job'],
                         holds=item['holds'], order_sha256=PC.digest(local)))
    return _orders('chapter-package', jobs, profile, rates)
