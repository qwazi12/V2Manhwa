"""Native prop evidence and state admission for a single typed scene.

Even an empty prop roster requires the independent source/native review.
The existing workers and their gates alone determine evidence acceptance.
"""
from pathlib import Path

from studio import typed_wind_requests as TW

FIELD = 'typed_state_inputs'
REVIEW = TW.PROP_REVIEW
KINDS = TW.STATE_KINDS
GLOBAL = TW.RUN.GLOBAL_STATE_ADMISSION_MODE
GLOBAL_KINDS = KINDS|{GLOBAL}
need = TW.need


def attach(refs,source_stage):
    """Register only the exact documentary review source before authorization."""
    TW._attach(refs,source_stage,[REVIEW])


def roots(graph,home):
    """Reject hidden, stale or aliased source packets before checking any workers."""
    by,out = graph[:2]
    inputs = TW._roots(graph,Path(home).resolve(),[REVIEW])
    ids = inputs.get(REVIEW,[])
    labels = [sid for sid,stage in by.items() if any(
        str(r.get('is','')).startswith('exact caller-pinned '+REVIEW)
        for r in stage.get('assets',{}).values() if isinstance(r,dict))]
    need(ids==labels,'hidden or duplicate native prop review')
    if ids:
        sid, = ids
        packet, = out[sid]
        need(Path(packet['path']).stat().st_nlink==1 and not any(
            o.get('source') and o.get('hash')==packet['hash']
            for other,items in out.items() if other!=sid for o in items),
            'prop review cannot reuse another original source')
    return inputs


def resume(m,project,home,graph,scope,orders,result):
    """Only a witnessed local sound continuation can discover a late prop review."""
    from studio import typed_prop_intake as PI
    stages = PI.stages(graph)
    if len(orders['scenes'])!=1 or orders['scenes'][0]['props'] or REVIEW in roots(graph,home):
        need(not stages,'private prop review outside an empty local scene')
        return result
    row, = scope[TW.TP.FIELD]
    parents = PI.inputs(graph,row)
    proposal = PI.replay(graph,parents)
    if proposal:
        sid = proposal['id']
        need(PI.verify_derived(m,project,parents,sid)==sid,'unwitnessed private prop proof')
        return result
    doc,requests,holds = result
    need(doc==project and not requests and holds and REVIEW in holds[0]['reason']
         and not stages,'expected the current missing prop review')
    digest,q = PI.pending(m,project,parents)
    need(TW.PC.hash_ok(digest),'exact current prop review subject required')
    if q is None:
        return project,[],[dict(holds[0],scope_sha256=digest),*holds[1:]]
    need(q==PI.proposal(digest,q['params']['packet_sha256'],parents,graph)
         and q['id'] not in graph[0],'changed private prop request')
    return TW._replay(project,home,graph,[q],[])


def batch(project,home,graph,scope,orders):
    """Replay wind first, then submit only the two ordinary state declarations."""
    home = Path(home).resolve()
    from studio import typed_prop_intake as PI
    private = PI.stages(graph)
    sources = roots(graph,home)
    need(not private or (not sources and len(orders['scenes'])==1 and not orders['scenes'][0]['props']),
         'mixed or unrelated private prop review')
    present = {sid for sid,items in graph[1].items() if any(o['kind'] in KINDS for o in items)}
    need(not KINDS.intersection(scope['bindings']) and present<=set(scope['auxiliary']),
         'state producers must belong to the local plan alone')
    if REVIEW in scope['bindings']:
        need(sources.get(REVIEW)==scope['bindings'][REVIEW] and REVIEW in sources,
             'substituted native prop review')
    else:
        need(set(sources.get(REVIEW,()))<=set(scope['auxiliary']),'unbound native prop review')
    doc,requests,waiting = TW.batch(project,home,graph,scope,orders)
    if requests or waiting:
        need(not present and not private,'state before required world and wind evidence')
        return doc,requests,waiting
    # Wind already checked this exact prop list against the reconstructed
    # projected plan and the independent department order, including [].
    scene, = orders['scenes']
    inputs = {**TW.roots(graph,home),**sources}
    proposals,holds,_ = TW._plan(graph,scope[TW.TP.FIELD],inputs,prop_count=len(scene['props']))
    state = [q for q in proposals if q['mode'] in KINDS]
    need([q['mode'] for q in state]==([] if holds else [TW.state.PROP_PROOF,TW.state.STATE_JOIN])
         and all(q['id'] in graph[0] for q in proposals if q['mode'] not in KINDS),
         'incomplete native state prerequisites')
    if state:
        positions = {sid:n for n,sid in enumerate(graph[0])}
        world_end = max(positions[q['id']] for q in proposals if q['mode'] not in KINDS)
        if private:
            sid, = private
            need(world_end<positions[sid] and all(positions[i]>positions[sid] for i in present),
                 'prop intake must follow the complete local world and precede state')
        need(all(positions[sid]>world_end for sid in present),
             'native admission declared before the world and wind batch')
    elif REVIEW not in sources:
        holds.insert(0,dict(scope=scene['scene'],reason='Independent source and native prop review required '
                            'in '+FIELD+'.'+REVIEW+', including scenes with no props.'))
    return TW._replay(project,home,graph,state,holds)


def global_batch(project,home,graph,scope,orders):
    """Follow approved local state with the source-global continuity declaration.

    A global admission is a separate gated artifact even with one local join.
    Authorization and witness checks stay in the caller and ordinary worker.
    """
    from studio import scene_production_roles as SPR
    from world import scene_global_state_admission as GS
    home = Path(home).resolve()
    by,out,_,anc,selected,guards = graph
    present = {s for s,items in out.items() if any(o['kind']==GLOBAL for o in items)}
    declared = {s for s,st in by.items() if TW.RUN.GLOBAL_STATE_ADMISSION_WORKER in st.get('run',())
                or GLOBAL in st.get('run',())}
    need(present==declared and GLOBAL not in scope['bindings'] and present<=set(scope['auxiliary'])
         and not any(o['kind'] in (TW.RUN.CHAPTER_GLOBAL_STATE_MODE,TW.RUN.CHAPTER_GLOBAL_SOURCE_MODE)
                     for items in out.values() for o in items),
         'foreign or hidden global state admission')
    doc,requests,waiting = batch(project,home,graph,scope,orders)
    if requests or waiting:
        need(not present,'global state declared before exact local state')
        return doc,requests,waiting
    design,row = SPR.typed_design_pair(project)
    need(scope[TW.TP.FIELD]==[row] and scope['rates']==[24,48,60],
         'current single projected plan and complete delivery clocks required')
    metric, = [s for s,items in out.items() if any(o['kind']==GS.MW.KIND for o in items)]
    join, = [s for s,items in out.items() if any(o['kind']==TW.state.STATE_JOIN for o in items)]
    deps = [metric,join]
    inputs = [out[s][0]['id'] for s in deps]
    need(inputs[0]==row['metric_work'] and metric in anc[join]
         and all(len(out[s])==1 for s in deps) and GS.roles([out[s][0]['kind'] for s in deps])
         and row['plan'] in selected[join] and design not in selected[join] and not guards[join],
         'exact selected metric work and ordinary local state join required')
    sid = 'tgs-'+TW.PC.digest([GLOBAL,row['scene'],row['native_range'],inputs])[:32]
    need(present==({sid} if sid in by else set()),'duplicate or substituted global state admission')
    q = dict(id=sid,mode=GLOBAL,inputs=inputs,needs=deps,params=dict(output_id=sid))
    return TW._replay(project,home,graph,[q],[])
