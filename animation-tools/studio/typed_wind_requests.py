"""Replay the existing native world and wind recipe for each typed scene.

Only declarations are derived. Documentary authoring, independent reviews,
current source grants and worker releases remain the ordinary runner's job.
"""
from pathlib import Path

from motion import worker as W
from studio import chapter_state_requests as state, chapter_sound_requests as sound
from studio import department_graph as DG, production_contract as PC, run as RUN
from studio import typed_plan_bindings as TP, typed_single_design as SD
from studio import typed_scene_successor as scenes

need = PC.need
FIELD = 'typed_wind_inputs'
ROLES = dict(continuity_author_source='continuity-author-source',
             continuity_author_review='continuity-author-review',
             world_directive_source='world-directive-source',
             world_directive_review='world-directive-review-packet',
             world_directive_support='world-directive-support',
             wind_authoring_source='wind-authoring-source',
             wind_review='wind-transition-review-packet',
             wind_support='wind-transition-support',
             air_review_packet='air-model-review-packet',
             air_field_reference='air-model-field-reference',
             air_material_references='air-model-material-reference')
MANY = {v for k,v in ROLES.items() if k in state.LISTS}
OPTIONAL = {'world-directive-support','wind-transition-support'}
PROP_REVIEW = 'prop-production-review'
STATE_KINDS = {state.PROP_PROOF,state.STATE_JOIN}
WIND = tuple(k.replace('_','-') for k in sound.WIND)
PRIOR = ('source-continuity-requirements','actor-visibility')
REVIEW = ROLES['continuity_author_review']
RAW = ROLES['continuity_author_source']
KINDS = {*PRIOR,'approved-source-continuity','approved-continuity-authoring',
         'approved-continuity-compile','world-source-evidence','world-directives',
         'world-compile','actor-state-plan','actor-state-tracks','air-roster','air-spec',
         *WIND,state.AIR_REQUEST,state.AIR_CALIBRATION,'air-tracks'}


def _label(key,n):
    return key+'-%04d'%(n+1) if key in MANY else key


def attach(refs,source_stage):
    """Declare only caller-supplied documents, before the original source grant."""
    _attach(refs,source_stage,ROLES.values())


def _attach(refs,source_stage,allowed):
    need(type(refs) is dict and refs and refs.keys()<=set(allowed),
         'unknown or empty typed world source roles')
    paths = set()
    for key,value in sorted(refs.items()):
        group = value if key in MANY else [value]
        need(type(group) is list and group,'nonempty typed world input required for '+key)
        for n,ref in enumerate(group):
            need(type(ref) is dict and set(ref)=={'path','sha256'} and PC.hash_ok(ref['sha256'])
                 and type(ref['path']) is str and Path(ref['path']).suffix=='.json'
                 and ref['path'].casefold() not in paths,'ambiguous or malformed world source '+key)
            paths.add(ref['path'].casefold())
            source_stage(_label(key,n),ref,department='world')


def roots(graph,home):
    """Resolve exact ordered source identities, distinct from independent approval."""
    return _roots(graph,home,ROLES.values())


def _roots(graph,home,roles):
    by,out = graph[:2]
    result,paths = {},set()
    for key in roles:
        prefix = 'src-'+key
        ids = sorted(s for s in by if s==prefix or s.startswith(prefix+'-'))
        if not ids:
            continue
        need(ids==['src-'+_label(key,n) for n in range(len(ids))],
             'ambiguous or incomplete world input series '+key)
        for sid in ids:
            o, = out[sid]
            f = o['path']
            path = Path(f)
            need(o.get('source') and o['kind']=='data' and PC.hash_ok(o['hash'])
                 and path.suffix=='.json' and f.casefold() not in paths
                 and by[sid]==dict(id=sid,department='world',kind='data',files=[f],
                    assets={f:{'sha256':o['hash'],'is':'exact caller-pinned '+sid[4:]}}),
                 'wrong or reused original world source '+key)
            paths.add(f.casefold())
            if home is not None:
                need(path.is_relative_to(Path(home).resolve()) and path.resolve()==path
                     and W.regular(f,key)[0]==o['hash'],'changed original world source '+key)
        result[key] = ids
    return result


def _intakes(graph):
    from studio import typed_continuity_intake as I
    return {sid for sid,st in graph[0].items() if sid.startswith('tci-')
            or I.MODE in st.get('run',()) or I.WORKER in st.get('run',())
            or any(o['kind']==I.KIND or o['id'].startswith('tci-') for o in graph[1][sid])}


def _deferred(graph,row,inputs):
    """Only the review may arrive late. The raw authoring remains an original root."""
    from studio import typed_continuity_intake as I
    declared = _intakes(graph)
    if (set(ROLES.values())-OPTIONAL-inputs.keys())!={REVIEW}:
        need(not declared,'mixed or incomplete continuity review sources')
        return None
    by,out = graph[:2]
    need(not any(str(a.get('is','')).startswith('exact caller-pinned '+REVIEW)
                 for st in by.values() for a in st.get('assets',{}).values() if isinstance(a,dict)),
         'hidden original continuity review')
    # Derive the ordinary ledger using the same recipe, without asking for
    # world source proofs until the independent author guard is available.
    prefix,_,_,used = _scene(graph,row,{})
    ledger, = prefix
    need(ledger['mode']=='approved-source-continuity','unexpected continuity prefix')
    raw, = inputs[RAW]
    parents = [row['plan'],row['stage'],ledger['id'],out[raw][0]['id']]
    intake = I.replay(graph,parents) if ledger['id'] in by else None
    need(declared==({intake['id']} if intake else set()),'unrelated continuity intake')
    if ledger['id'] in by:
        order = list(by)
        pos = order.index(ledger['id'])+1
        need((intake and order[pos:pos+1]==[intake['id']]) or (not intake and pos==len(order)),
             'interrupted continuity review sequence')
    return prefix,used,parents,intake


def _waiting(row):
    return [dict(scope=row['scene'],reason='Current independent continuity-author-review required '
                 'for this plan, stage, approved continuity ledger and original authoring source.')]


def continuity_inputs(graph,scope):
    """Extra artifact IDs the signed preview must verify before private discovery."""
    row, = scope[TP.FIELD]
    deferred = _deferred(graph,row,roots(graph,None))
    if not deferred:
        return []
    _,_,parents,intake = deferred
    if parents[2] not in graph[0]:
        return []
    stages = [parents[2]]+([intake['id']] if intake else [])
    need(set(stages)<=set(scope['auxiliary']) and not any(
        set(stages).intersection(group) for group in scope['bindings'].values()),
        'continuity review cannot replace an original role')
    return parents+stages[1:]


def resume(m,project,home,graph,scope,orders,result):
    """Called only after signed preview replay and current parent receipts."""
    from studio import typed_continuity_intake as I
    scenes.MA.active(scenes.SP.M.MODE)
    parents = continuity_inputs(graph,scope)
    need(parents and len(orders['scenes'])==1 and scope['project_sha256']==PC.digest(project)
         and graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,Path(home).resolve()),
         'current local review scope required')
    if len(parents)==5:
        sid = parents[-1]
        need(I.verify_derived(m,project,parents[:4],sid)==sid,'foreign continuity review')
        return result
    row, = scope[TP.FIELD]
    need(result==(project,[],_waiting(row)) and batch(project,home,graph,scope,orders)==result,
         'current complete world inputs and pending continuity review required')
    digest,q = I.pending(m,project,parents)
    need(PC.hash_ok(digest),'current signed review scope required')
    if q is None:
        return project,[],[dict(_waiting(row)[0],scope_sha256=digest)]
    need(q==I.proposal(digest,q['params']['packet_sha256'],parents,graph)
         and q['id'] not in graph[0],'substituted continuity packet')
    return _replay(project,home,graph,[q],[])


def _plan(graph,rows,inputs,*,prop_count=None):
    """Replay the chapter recipe with this projection and its selected actor geometry."""
    row, = rows
    original = SD._stages(graph[0])
    need(row['stages']['plan']!=original['plan'] and row['native_range'][0]==0,
         'one complete source clock and separate local plan required')
    deferred = _deferred(graph,row,inputs)
    intake = None
    if deferred:
        prefix,used,_,intake = deferred
        if not intake:
            need(prop_count is None,'continuity review required before state')
            _inventory(graph,KINDS|STATE_KINDS,used|{s for k,s in original.items() if k in KINDS})
            return prefix,_waiting(row),{row['scene']:{}}
    requests,waiting,winds,used = _scene(graph,row,inputs,prop_count=prop_count,intake=intake)
    if intake:
        need(requests[:1]==prefix and requests[1]['mode']=='approved-continuity-authoring',
             'wrong deferred continuity prefix')
        requests.insert(1,intake)
        # State admission follows sound, but the wind sequence itself must
        # remain contiguous, even when a caller replays bindings directly.
        sequence = [q['id'] for q in requests if q['mode'] not in STATE_KINDS]
        order = list(graph[0])
        at = order.index(sequence[0])
        present = [s for s in sequence if s in graph[0]]
        need(present==sequence[:len(present)]==order[at:at+len(present)]
             and (present==sequence or present[-1]==order[-1]),'interrupted private world batch')
    kinds = KINDS if prop_count is None else KINDS|STATE_KINDS
    _inventory(graph,kinds,used|{s for k,s in original.items() if k in KINDS})
    return requests,waiting,{row['scene']:winds}


def _scene(graph,row,inputs,*,prop_count=None,intake=None):
    by,out,_,_,selected,guards = graph
    scene = row['scene']
    need(all(
         RUN.coordinator_mode(by[row['stages'][k]])==TP.MODES[k]
         and out[row['stages'][k]][0]['id']==row[k] for k in TP.LOCAL),
         'missing ordinary local producers or original plan alias')
    local = TP._geometry(row,graph,{})
    def actor(role):
        return [out[local[role+'@'+who][0]][0]['id'] for who in row['actors']]
    owners = {o['id']:s for s,items in out.items() for o in items}
    registered = {out[s][0]['id']:out[s][0] for group in inputs.values() for s in group}
    evidence = {}
    roles = dict(ROLES)
    if prop_count is not None:
        roles['prop_review_packet'] = PROP_REVIEW
    need(inputs.keys()<=set(roles.values()),'unknown world or state role')
    for field,key in roles.items():
        if key in inputs:
            items = [out[s][0] for s in inputs[key]]
            evidence[field] = items if key in MANY else items[0]
    if intake:
        from studio import typed_continuity_intake as I
        review, = out[intake['id']]
        need(REVIEW not in inputs and not review.get('source') and review['id']==intake['id']
             and review['kind']==I.KIND,'continuity guard must be a distinct derived review')
        evidence['continuity_author_review'] = review

    def role(item,kind,source):
        if intake and item==review:
            # continue_state names the documentary slot as data. Preserve
            # the actual, independently gated kind in the dependency graph.
            need(source and kind=='data' and item['kind']==I.KIND,'wrong continuity review role')
            return review['id']
        need(source and kind==item['kind']=='data' and item==registered.get(item['id']),
             'foreign world evidence source')
        return item['id']

    requests,used = [],set()
    def add(loc,label,mode,ids,guard,params):
        expected = dict(scoped=True)
        if mode==state.PROP_PROOF:
            expected['terminal_i'] = stop-start
        need(loc==scene and params==expected and len(ids)+len(guard)==len(set(ids+guard)),
             'aliased or unscoped world inputs')
        deps = [owners[i] for i in ids+guard]
        need(len(set(deps))==len(deps) and all(len(out[s])==1 for s in deps if s in by),
             'ambiguous world producer')
        if mode in PRIOR:
            sid, = [s for s in by if list(selected[s])==ids and set(guards[s])==set(guard)
                    and any(o['kind']==mode for o in out[s])]
        else:
            sid = 'tw-'+PC.digest([row['plan'],scene,label,ids,guard])[:32]
        params = dict(params,output_id=sid)
        worker,dept,makes = DG.declaration(mode,sid,params)
        need(len(makes)==1 and makes[0]['id']==sid and sid not in used,
             'missing, duplicate or ambiguous world declaration')
        if sid in by:
            st = by[sid]
            need(st['run'][1]==worker and st['department']==dept and st['makes']==makes
                 and st.get('retries')==0 and (mode in DG.NATIVE_TRACK_MODES or mode==state.PROP_PROOF
                                                or RUN.coordinator_mode(st)==mode)
                 and not st.get('diagnostic') and list(selected[sid])==ids
                 and set(guards[sid])==set(guard) and st['needs']==deps
                 and owners[sid]==sid,'different world producer, selection or guard '+mode)
            used.add(sid)
        else:
            need(sid not in owners and mode not in PRIOR,'world identity collision or missing local predecessor')
            owners[sid] = sid
        if mode not in PRIOR:
            requests.append(dict(id=sid,mode=mode,needs=deps,inputs=ids,params=params))
        return sid

    start,stop = row['native_range']
    need(0<=start<stop,'positive local native duration required')
    holds = []
    result = state.continue_state(add,{k:row[k] for k in ('scene','plan','stage','motion','camera')},
        scene,out['source-normalization'][0]['id'],out['reading-normalization'][0]['id'],
        actor('skeleton'),actor('articulation'),evidence,stop-start,
        lambda scope,reason: holds.append(dict(scope=scope,reason=reason)),role,prop_count=prop_count)
    # Neither the world recipe's prop review nor its complete state admission
    # is a wind prerequisite. Never turn a wind result into a state approval.
    missing = [key for key in ROLES.values() if key not in OPTIONAL and key not in inputs]
    if intake:
        need(missing==[REVIEW],'incomplete world inputs for private review')
        missing = []
    winds = {k.replace('_','-'):[result[k]] for k in sound.WIND if k in result}
    need((len(winds)==len(WIND))==(not missing),'incomplete or unauthorized wind recipe')
    if missing:
        need(holds,'missing independent world records must be reported')
        waiting = [dict(scope=scene,reason='Current independent world inputs required: '+', '.join(missing))]
    else:
        waiting = []
    if prop_count is not None:
        need(not missing and ('state_join' in result)==(not holds),
             'incomplete wind or unsupported native admission')
        waiting = holds
    return requests,waiting,winds,used


def _inventory(graph,kinds,used):
    inventory = {s for s,items in graph[1].items() if any(o['kind'] in kinds for o in items)}
    need(inventory==used,'unrelated, repeated or hidden local world producer')


def _separate(project,home,graph,scope,orders):
    requests,wind,_,_ = _separate_batches(project,home,graph,scope,orders,include_state=False)
    return requests,wind


def _separate_batches(project,home,graph,scope,orders,*,include_state):
    """Rebuild each scene against only its own original world documents."""
    from studio import typed_world_inputs as TWI, department_work_roster as DW
    need(not _intakes(graph),'one-scene continuity intake in a separate scene graph')
    rows = scope[TP.FIELD]
    need(len(rows)==len(orders['scenes'])>1 and scope['audio_mode']==orders['profile']['audio_mode']=='wordless'
         and not (set(TP.GLOBAL)|TWI.ROLES|KINDS|STATE_KINDS).intersection(scope['bindings']),
         'separate wordless plans and world sources required')
    TP.verify_scope(project,scope,home,graph)
    _,_,assembly = TP._original(project,home,graph,scope)
    roots_by_scene = TWI.roots(graph,home,orders)
    requests,used,wind = [],set(),{}
    states,waiting = [],[]
    auxiliary = set(scope['auxiliary'])
    for row,scene,source in zip(rows,orders['scenes'],assembly['scenes'],strict=True):
        TP._match_scene(row,scene,orders['profile'])
        plan = source['plan']
        name = scene['scene']
        need(source['id']==name and plan['plan_sha256']==scene['source_plan_sha256']
             and scene['props']==[p['id'] for p in plan['props']]
             and not DW.turn_owed(DW.turn_force_scope(plan)),
             'current local world plan without an outstanding grounded turn required')
        refs = roots_by_scene[name]
        need(all(s in auxiliary for group in refs.values() for s in group),
             'unbound local world source')
        inputs = refs if include_state else {k:v for k,v in refs.items() if k in ROLES.values()}
        batch,holds,wind[name],local = _scene(graph,row,inputs,
                                             prop_count=len(plan['props']) if include_state else None)
        need((include_state or not holds) and not used.intersection(local) and local<=auxiliary,
             'incomplete, shared or incorrectly bound world declarations')
        used.update(local)
        state_batch = [q for q in batch if q['mode'] in STATE_KINDS]
        need([q['mode'] for q in state_batch]==(
            [state.PROP_PROOF,state.STATE_JOIN] if include_state and not holds else []),
            'incomplete native state declarations for local plan')
        requests.extend(q for q in batch if q['mode'] not in STATE_KINDS)
        states.extend(state_batch)
        waiting.extend(holds)
    need(len({q['id'] for q in requests+states})==len(requests)+len(states),
         'shared scene world or state producer')
    _inventory(graph,KINDS|STATE_KINDS if include_state else KINDS,used)
    return requests,wind,states,waiting


def bindings(graph,rows):
    """Resolve completed declarations only, with no grant or approval credit."""
    requests,waiting,result = _plan(graph,rows,roots(graph,None))
    need(not waiting and all(q['id'] in graph[0] for q in requests),
         'complete current wind and calibrated air declarations required')
    return result


def batch(project,home,graph,scope,orders):
    """Append the available world declarations, without running any worker."""
    home = Path(home).resolve()
    need(graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
         and len(scope[TP.FIELD])==len(orders['scenes'])>=1,
         'exact typed scene graph required for wind')
    setup = scenes.DS.prepare(project,home,orders,scenes.W.sha(scenes.PF.canon(orders)),
                              scope=(PC.canon(scope),PC.digest(scope)))
    return _world(project,home,graph,scope,orders,setup)


def _world(project,home,graph,scope,orders,setup):
    from studio import department_work_roster as DW
    _,pending,waiting = scenes._proposals(project,home,graph,scope,setup)
    if pending or waiting:
        return project,[],waiting or [dict(scope=scope[TP.FIELD][0]['scene'],
                                          reason='Current ordinary scene declarations required.')]
    if len(orders['scenes'])>1:
        proposals,_ = _separate(project,home,graph,scope,orders)
        return _replay(project,home,graph,proposals,[])
    scene, = orders['scenes']
    _,_,assembly = TP._original(project,home,graph,scope)
    source_scene, = assembly['scenes']
    plan = source_scene['plan']
    need(source_scene['id']==scene['scene'] and plan['plan_sha256']==scene['source_plan_sha256']
         and scene['props']==[p['id'] for p in plan['props']]
         and not DW.turn_owed(DW.turn_force_scope(plan)),
         'current local source plan without an outstanding grounded turn required')
    inputs = roots(graph,home)
    if _intakes(graph):
        need(len(continuity_inputs(graph,scope))==5,'foreign continuity review stage')
    for key in ROLES.values():
        ids = inputs.get(key,[])
        if key in scope['bindings']:
            need(ids and scope['bindings'][key]==ids,'substituted world source '+key)
        else:
            need(set(ids)<=set(scope['auxiliary']),'unbound world source '+key)
    proposals,waiting,_ = _plan(graph,scope[TP.FIELD],inputs)
    return _replay(project,home,graph,proposals,waiting)


def _replay(project,home,graph,proposals,waiting):
    """Rebuild the complete contiguous prefix for this declaration batch."""
    existing = [q for q in proposals if q['id'] in graph[0]]
    missing = [q for q in proposals if q['id'] not in graph[0]]
    need(proposals==existing+missing,'missing earlier world producer')
    if existing:
        # Recreate every existing command through DG, including implicit
        # selections and the distinct visibility and air track CLI layouts.
        stages = project['stages']
        at = next(i for i,s in enumerate(stages) if s['id']==existing[0]['id'])
        original = dict(project,stages=stages[:at])
        rebuilt = DG.extend(original,existing,home)['project']
        need(rebuilt['stages']==stages[:at+len(existing)],'changed world command or declaration order')
    doc = DG.extend(project,missing,home)['project'] if missing else project
    return doc,missing,waiting
