"""Replay the existing native world and wind recipe for each typed scene.

Only declarations are derived. Documentary authoring, independent reviews,
current source grants and worker releases remain the ordinary runner's job.
"""
from collections import namedtuple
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
DIRECTIVE = ROLES['world_directive_review']
TRANSITION = ROLES['wind_review']
AIR = ROLES['air_review_packet']
_Review = namedtuple('_Review','slot worker anchor parents proposal')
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
    from studio import typed_continuity_intake as C, typed_directive_intake as D, typed_air_intake as A
    return {sid for sid,st in graph[0].items() if sid.startswith(('tci-','tdi-','tai-'))
            or any(a.MODE in st.get('run',()) or a.WORKER in st.get('run',()) for a in (C,D,A))
            or any(o['kind'] in (C.KIND,D.KIND,A.KIND) or o['id'].startswith(('tci-','tdi-','tai-'))
                   for o in graph[1][sid])}


def _deferred(graph,row,inputs):
    """Rebuild only the exact review slots reached so far, in worker order."""
    from studio import typed_continuity_intake as C, typed_directive_intake as D, typed_air_intake as A
    declared = _intakes(graph)
    missing = set(ROLES.values())-OPTIONAL-inputs.keys()
    if not missing or not missing<={REVIEW,DIRECTIVE,TRANSITION,AIR}:
        need(not declared,'mixed or incomplete private world sources')
        return []
    by,out = graph[:2]
    need(not any(str(a.get('is','')).startswith('exact caller-pinned '+k)
                 for st in by.values() for a in st.get('assets',{}).values()
                 if isinstance(a,dict) for k in missing),'hidden original world review')

    def artifact(sid):
        o, = out[sid]
        return o['id']

    def given(key):
        sid, = inputs[key]
        return artifact(sid)

    # Prop review enters only with the later state batch. The world prefix
    # must replay identically there and before any prop packet was supplied.
    world = {k:v for k,v in inputs.items() if k in ROLES.values()}
    reviews = []
    for slot,worker,mode in ((REVIEW,C,'approved-source-continuity'),
                             (DIRECTIVE,D,'approved-continuity-compile'),
                             (TRANSITION,D,'approved-air-spec'),
                             (AIR,A,state.AIR_REQUEST)):
        if slot not in missing:
            continue
        # The independent ledger precedes both authoring and world adoption.
        # continue_state can otherwise declare world evidence out of sequence.
        prefix,_,_,_ = _scene(graph,row,{} if slot==REVIEW else world,reviews=reviews)
        need(prefix and prefix[-1]['mode']==mode,'unexpected native review boundary')
        anchor = prefix[-1]['id']
        if slot==REVIEW:
            parents = [row['plan'],row['stage'],anchor,given(RAW)]
        elif slot==AIR:
            parents = [anchor,given(ROLES['air_field_reference']),
                       *(artifact(s) for s in inputs[ROLES['air_material_references']])]
        else:
            raw,support = (('world_directive_source','world_directive_support') if slot==DIRECTIVE
                           else ('wind_authoring_source','wind_support'))
            parents = [artifact('source-normalization'),artifact('reading-normalization'),
                       row['plan'],row['stage'],row['motion'],given(ROLES[raw]),
                       *(artifact(s) for s in inputs.get(ROLES[support],()))]
        need(len(parents)==len(set(parents)),'aliased review inputs')
        q = worker.replay(graph,parents) if anchor in by else None
        reviews.append(_Review(slot,worker,anchor,parents,q))
        if not q:
            break
    actual = [r.proposal['id'] for r in reviews if r.proposal]
    need(len(set(actual))==len(actual) and set(actual)==declared,'foreign or repeated world intake')
    return reviews


def _waiting(row,slot):
    target = {REVIEW:'plan, stage, approved continuity ledger and original authoring source',
              DIRECTIVE:'local plan, stage, motion, world directive source and its supporting evidence',
              TRANSITION:'local plan, stage, motion, wind transition source and its supporting evidence',
              AIR:'current air calibration request and independent field and material references'}
    return [dict(scope=row['scene'],reason='Current independent '+slot+' required for the '+target[slot]+'.')]


def continuity_inputs(graph,scope):
    """Extra artifact IDs the signed preview must verify before private discovery."""
    row, = scope[TP.FIELD]
    ids,stages = [],set()
    for r in _deferred(graph,row,roots(graph,None)):
        if r.anchor not in graph[0]:
            break
        ids.extend([*r.parents,r.anchor])
        stages.add(r.anchor)
        if r.proposal:
            sid = r.proposal['id']
            ids.append(sid)
            stages.add(sid)
    need(stages<=set(scope['auxiliary']) and not any(
        stages.intersection(group) for group in scope['bindings'].values()),
        'private world review cannot replace an original role')
    return list(dict.fromkeys(ids))


def resume(m,project,home,graph,scope,orders,result):
    """Called only after signed preview replay and current parent receipts."""
    scenes.MA.active(scenes.SP.M.MODE)
    need(continuity_inputs(graph,scope) and len(orders['scenes'])==1
         and scope['project_sha256']==PC.digest(project)
         and graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,Path(home).resolve()),
         'current local review scope required')
    row, = scope[TP.FIELD]
    for r in _deferred(graph,row,roots(graph,home)):
        if r.anchor not in graph[0]:
            break
        if r.proposal:
            sid = r.proposal['id']
            need(r.worker.verify_derived(m,project,r.parents,sid)==sid,'foreign private world review')
            continue
        waiting = _waiting(row,r.slot)
        need(result==(project,[],waiting) and batch(project,home,graph,scope,orders)==result,
             'current complete world inputs and pending review required')
        digest,q = r.worker.pending(m,project,r.parents)
        need(PC.hash_ok(digest),'current signed review scope required')
        if q is None:
            return project,[],[dict(waiting[0],scope_sha256=digest)]
        need(q==r.worker.proposal(digest,q['params']['packet_sha256'],r.parents,graph)
             and q['id'] not in graph[0],'substituted private world packet')
        return _replay(project,home,graph,[q],[])
    return result


def _plan(graph,rows,inputs,*,prop_count=None):
    """Replay the chapter recipe with this projection and its selected actor geometry."""
    row, = rows
    original = SD._stages(graph[0])
    need(row['stages']['plan']!=original['plan'] and row['native_range'][0]==0,
         'one complete source clock and separate local plan required')
    reviews = _deferred(graph,row,inputs)
    pending = reviews[-1] if reviews and not reviews[-1].proposal else None
    need(not pending or prop_count is None,'complete private world evidence required before state')
    available = {} if pending and pending.slot==REVIEW else inputs
    requests,waiting,winds,used = _scene(graph,row,available,prop_count=prop_count,reviews=reviews)
    if pending:
        need(requests[-1]['id']==pending.anchor,'declaration beyond a pending review')
        waiting = _waiting(row,pending.slot)
    if reviews:
        # State admission follows sound, but the wind sequence itself must
        # remain contiguous, even when a caller replays bindings directly.
        sequence = [q['id'] for q in requests if q['mode'] not in STATE_KINDS]
        order = list(graph[0])
        present = [s for s in sequence if s in graph[0]]
        if present:
            at = order.index(present[0])
            need(present==sequence[:len(present)]==order[at:at+len(present)]
                 and ((not pending and present==sequence) or present[-1]==order[-1]),
                 'interrupted private world batch')
    kinds = KINDS if prop_count is None and not pending else KINDS|STATE_KINDS
    _inventory(graph,kinds,used|{s for k,s in original.items() if k in KINDS})
    return requests,waiting,{row['scene']:winds}


def _scene(graph,row,inputs,*,prop_count=None,reviews=()):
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
    derived,insert = {},{}
    if prop_count is not None:
        from studio import typed_prop_intake as PI
        if PI.stages(graph):
            need(prop_count==0 and PROP_REVIEW not in inputs,
                 'private prop review requires exactly the empty local prop roster')
            proposal = PI.replay(graph,PI.inputs(graph,row))
            sid = proposal['id']
            packet, = out[sid]
            need(not packet.get('source') and packet['kind']==PI.KIND and packet['id']==sid,
                 'foreign or unregistered private prop declaration')
            derived[sid] = evidence['prop_review_packet'] = packet
    for r in reviews:
        if not r.proposal:
            continue
        sid = r.proposal['id']
        review, = out[sid]
        field, = [k for k,v in ROLES.items() if v==r.slot]
        need(r.slot not in inputs and not review.get('source') and review['id']==sid
             and review['kind']==r.worker.KIND and sid not in derived and r.anchor not in insert,
             'private review must be a distinct derived packet')
        derived[sid] = evidence[field] = review
        insert[r.anchor] = r.proposal

    def role(item,kind,source):
        if item['id'] in derived:
            # continue_state names the documentary slot as data. Preserve
            # the actual, independently gated kind in the dependency graph.
            need(source and kind=='data' and item==derived[item['id']],'wrong private world review role')
            return item['id']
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
            if sid in insert:
                requests.append(insert.pop(sid))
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
    need(not insert,'detached private world intake')
    missing = [key for field,key in ROLES.items() if key not in OPTIONAL and field not in evidence]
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
        need(continuity_inputs(graph,scope),'foreign private world review stage')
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
