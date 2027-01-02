"""Closed declaration replay for the one-scene reader successor.

The native metadata CLIs have no in-process coordinator. Recreate their
actual batches before admitting their scripts to inventory discovery.
This is structural only. The caller still verifies the signed project,
source inventory, actual publications, receipts and independent witnesses.
"""
from studio import production_contract as PC, run as RUN

need = PC.need
KINDS = ('actor-visibility','shot-plan','xsheet','picture-plan','actor-state-tracks',
         'air-tracks','sound-plan','prop-continuity-production')


def _commands(stages):
    """Inventory only. The kind or a familiar script name cannot authorize a command."""
    native = {}
    for st in stages:
        if RUN.coordinator_mode(st):
            continue
        need('run' in st and 'files' not in st and not RUN.media_stage(st)
             and len(st.get('makes',()))==1 and type(st.get('retries')) is int
             and st['retries']==0 and 'diagnostic' not in st,
             'Unsupported private successor worker.')
        o, = st['makes']
        kind = o['kind']
        need(kind in KINDS and kind not in native and o['id']==st['id'],
             'Unknown, repeated or aliased native metadata stage.')
        native[kind] = st['id']
    need(tuple(native)==KINDS[:len(native)] and ('shot-plan' in native)==('xsheet' in native),
         'Incomplete or reordered native metadata batch.')
    return native


def _prefix(project,end,scope,home):
    """Re-pin the declaration view. Never re-pin the signed project or any evidence."""
    part = dict(project,stages=project['stages'][:end])
    graph = PC.project_structure(part,RUN.PL.POLICY,PC.ROOT,home)
    view = dict(scope,project_sha256=PC.digest(part),
                auxiliary=[sid for sid in scope['auxiliary'] if sid in graph[0]])
    return part,home,graph,view


def replay(project,home,start,orders):
    """Only after the reader seals, private signature and pinned setup have replayed."""
    from studio import typed_review_desk as desk, typed_review_handoff as H
    from studio import typed_scene_successor as scenes, typed_sound_requests as sound
    from studio import typed_state_requests as state, typed_wind_requests as wind
    from studio import typed_prop_intake as PI

    stages = project['stages']
    native = _commands(stages[start:])
    need(native,'Expected a native metadata continuation.')
    graph = PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
    scope,_ = desk._declarations(project,PC.canon(project),home,graph)
    row, = scope[scenes.TP.FIELD]
    private = PI.stages(graph)
    need(not private or ('sound-plan' in native and not orders['scenes'][0]['props']
                         and not state.roots(graph,home)),
         'Private prop intake requires the original empty scene and sound plan.')
    positions = {st['id']:i for i,st in enumerate(stages)}
    at = positions[row['stages']['camera']]+1
    need(at>=start and all(positions[sid]>=at for sid in native.values()),
         'Native metadata before its local plan.')

    # Recompute visibility, shot/exposure and picture/guide from the previous
    # graph, including implicit selections, scoped IDs and omitted guard siblings.
    for kind in ('actor-visibility','shot-plan','picture-plan'):
        if kind not in native:
            return
        doc,requests,_ = scenes.batch(*_prefix(project,at,scope,home),orders)
        end = len(doc['stages'])
        need(requests and at<=positions[native[kind]]<end
             and PC.canon(stages[at:end])==PC.canon(doc['stages'][at:]),
             'Different local metadata worker, order, inputs or guards.')
        at = end
    if 'actor-state-tracks' not in native:
        return

    # Wind may be held between the actor and AIR tracks. The original world
    # recipe must account for every declared track, including deferred reviews.
    roots = wind.roots(graph,home)
    world,_,_ = wind._plan(graph,[row],roots)
    # A private response is appended alone. Its consumers are a later
    # successor and cannot receive credit until they have actually appeared.
    existing = [q for q in world if q['id'] in graph[0]]
    need(existing and existing==world[:len(existing)] and
         all(native[k] in {q['id'] for q in existing if q['mode']==k}
             for k in ('actor-state-tracks','air-tracks') if k in native) and
         (existing==world or existing[-1]['id'] in wind._intakes(graph)),
         'Interrupted or partial local world batch.')
    first = positions[existing[0]['id']]
    need(first>at and H.preview_frontier(dict(project,stages=stages[:first])),
         'Complete preview declarations required before native tracks.')
    rebuilt = wind.DG.extend(dict(project,stages=stages[:first]),existing,home)['project']
    need(PC.canon(rebuilt['stages'][first:])==PC.canon(stages[first:first+len(existing)]),
         'Changed native world metadata or private evidence declaration.')
    if 'sound-plan' not in native:
        return
    at = first+len(world)
    doc,requests,holds = sound.batch(*_prefix(project,at,scope,home),orders)
    need(not holds and len(requests)==1 and positions[native['sound-plan']]==at
         and PC.canon(doc['stages'][at:])==PC.canon(stages[at:at+1]),
         'Different scoped sound plan or missing world evidence.')
    # A prop proof has no direct sound parents. Rebuild at the actual
    # boundary so moving an intact state batch ahead of the mix cannot pass.
    at += 1
    if len(stages)==at:
        return
    doc,requests,holds = sound.mix_batch(*_prefix(project,at,scope,home),orders)
    end = len(doc['stages'])
    need(requests and not holds and PC.canon(doc['stages'][at:])==PC.canon(stages[at:end]),
         'Complete contiguous sound mix required immediately after the sound plan.')
    at = end
    if private:
        q = PI.replay(graph,PI.inputs(graph,row))
        need(q and positions[q['id']]==at,'Private prop review must immediately follow the mix.')
        at += 1
    if len(stages)==at:
        return
    doc,requests,holds = state.batch(*_prefix(project,at,scope,home),orders)
    end = len(doc['stages'])
    need(requests and not holds and native.get(wind.state.PROP_PROOF)==stages[at]['id']
         and PC.canon(doc['stages'][at:])==PC.canon(stages[at:end]),
         'Complete native state batch required after sound and any private prop review.')
    args = project,home,graph,scope,orders
    need(sound.mix_batch(*args)==(project,[],[]) and state.batch(*args)==(project,[],[]),
         'Incomplete sound or prop state declarations.')
