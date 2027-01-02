"""Ordinary scene metric evidence to depth, light and visibility orders.

Visibility needs independent signatures on the actual registered request,
depth and light. Declarations cannot qualify an observer or supply paint.
"""
from pathlib import Path

from studio import typed_receiver_requests as R
from render import source_shadow_request as SSR

PC,DS,OP,TW,C,need = R.PC,R.DS,R.OP,R.TW,R.C,R.need
A,EV,N,L,SSV = C.A,OP.EV,OP.N,OP.L,OP.SSV
ENV = 'optical-environment-observation'
OCC = 'optical-occlusion'
LIGHT = 'optical-physical-light-proof'
ASK = 'optical-physical-light-intent'
CHECKS = {
    EV.KIND: [('environment-visual',EV.RULE),('production-visual','OMP-ENV-ALL'),
              ('optical-metric-writer','OMW-WRITER')],
    N.KIND: [('native-occlusion',N.RULE),('production-depth','OMP-OCCLUSION'),
             ('optical-metric-writer','OMW-WRITER')],
    L.REQUEST: [('physical-light-request','OPL-REQUEST-01')],
    L.KIND: [('independent-physical-light','OPL-PROOF')],
    SSR.KIND: [('source-shadow-request',SSR.RULE)],
    SSV.KIND: [('independent-shadow-visibility','SSV-PROOF')],
}


def _request(order,clock,inputs,owners,kinds):
    name = order['role']
    mode = DS._mode(order)
    need(order['applicable'] and order['many'] and order['mode']=='production'
         and mode==OP.coordinator(name,native=True) and mode in CHECKS
         and all(i in owners for i in inputs)
         and OP.exact_roles(name,[kinds[i] for i in inputs],native=True),
         'wrong native occlusion or light order')
    sid = 'toc-'+PC.digest([order['id'],order['order_sha256'],clock,inputs])[:36]
    deps = [owners[i] for i in inputs]
    need(len(set(deps))==len(inputs) and (sid not in owners or
         (owners[sid]==sid and kinds[sid]==mode)),'aliased native measurement')
    fps,shot,tick = clock
    params = dict(output_id=sid,fps=fps,shot=shot,i=tick)
    if mode in (EV.KIND,N.KIND):
        params['logical'] = 'all'
    owners[sid],kinds[sid] = sid,mode
    return dict(id=sid,mode=mode,inputs=inputs,needs=deps,params=params)


def _owners(graph):
    by,out = graph[:2]
    owners = {o['id']:s for s,items in out.items() if len(items)==1 and
              not by[s].get('diagnostic') for o in items}
    return owners,{i:out[s][0]['kind'] for i,s in owners.items()}


def _orders(graph,z,scene,profile,package,batches,refs,groups,designs,F):
    """Use only the receiver caller's independently replayed measurement pairs."""
    DS.contract(scene,profile)
    by,_,_,_,selected,guards = graph
    owners,kinds = _owners(graph)
    orders = {q['role']:q for q in scene['orders']}
    rq = z['render_request']
    targets,missing = R.S._targets(scene,groups,designs,F)
    need(scene['scene']==z['scene'] and scene['props']==[] and z['prop_count']==0 and refs
         and targets and not missing and profile['render_mode']=='ordinary-prop',
         'complete empty-prop caster, design and receiver scope required')
    records = {k:{} for k in (EV.RAW_KIND,EV.OBS_KIND,N.COVER,N.DEPTH)}
    for group in batches.values():
        for q in group:
            sid,mode = q['id'],q['mode']
            need(owners.get(sid)==sid and kinds[sid]==mode and not guards[sid]
                 and list(selected[sid])==q['inputs'] and R.RUN.coordinator_mode(by[sid])==mode
                 and by[sid]['makes']==TW.DG.declaration(mode,sid,q['params'])[2],
                 'stale receiver or actor measurement')
            if mode!=R.MR.KIND:
                key = R._key(by[sid]['makes'][0])
                need(key not in records[mode],'repeated receiver or actor use')
                records[mode][key] = sid
    raw,observed,cover,depth = records.values()
    clocks = sorted({(int(u['rate']),u['shot'],u['i']) for units in targets.values() for u in units},
                    key=lambda key:(key[0],key[2],key[1]))
    layers = sorted(l['id'] for l in F['layerplan']['layers'] if l['kind']=='part')
    need(layers and raw.keys()==observed.keys()=={(*k,EV.BACKGROUND) for k in clocks}
         and refs.keys()==cover.keys()==depth.keys()=={(*k,lid) for k in clocks for lid in layers},
         'incomplete native receiver, actor coverage or depth roster')
    environment,occlusion,light = [],[],[]
    frames = {}
    def add(batch,role,inputs):
        q = _request(orders[role],clock,inputs,owners,kinds)
        batch.append(q)
        return q['id']
    for clock in clocks:
        bg = (*clock,EV.BACKGROUND)
        need(list(selected[raw[bg]])==[rq,package]
             and list(selected[observed[bg]])[:-1]==[rq,package,raw[bg]],
             'receiver and measurement differ')
        env = add(environment,ENV,[rq,package,raw[bg],observed[bg]])
        parts,views = [],[]
        for lid in layers:
            k = (*clock,lid)
            support,d,ref = cover[k],depth[k],refs[k]
            raster = list(selected[support])[1]
            need(list(selected[support])[:-1]==[rq,raster,z['picture'],package,ref]
                 and list(selected[d])[:-1]==[rq,raster,support,package,ref]
                 and R._key(by[owners[ref]]['makes'][0])==k,'wrong actor, pose or coverage pair')
            parts.extend([raster,support,d])
            views.append(ref)
        noc = add(occlusion,OCC,[rq,package,env,z['prop_layer_scope'],*parts])
        ids = [rq,package,env,noc,z['camera'],z['light'],*views]
        ask = add(light,ASK,ids)
        proof = add(light,LIGHT,[*ids,ask])
        frames[clock] = [rq,noc,proof]
    return [environment,occlusion,light],frames


def _visibility_requests(graph,scene,frames):
    """Declare both sides of each late observation, never a new source root."""
    owners,kinds = _owners(graph)
    need(frames and not any(o['kind']==SSV.INTENT for rows in graph[1].values() for o in rows),
         'native visibility requires a derived request, no supplied intent')
    orders = {q['role']:q for q in scene['orders']}
    by = graph[0]
    for kind,pos in ((N.KIND,1),(L.KIND,2)):
        roster = [sid for sid,k in kinds.items() if k==kind]
        need(roster==[parents[pos] for parents in frames.values()],
             'missing, swapped or repeated shadow frame source')
    result = []
    for clock,parents in frames.items():
        rq,noc,light = parents
        need(by[light]['inputs'][:4]==[*by[noc]['inputs'][:3],noc]
             and by[noc]['inputs'][0]==rq and all(R._key(by[i]['makes'][0])==(*clock,'all')
             for i in (noc,light)),'different receiver, light or visibility clock')
        ask = _request(orders[SSV.INTENT],clock,parents,owners,kinds)
        proof = _request(orders[SSV.KIND],clock,[*parents,ask['id']],owners,kinds)
        result.extend((ask,proof))
    return result


def _replay(project,home,graph,batches):
    """Every existing group must exactly replay. Offer the first missing group only."""
    by,out = graph[:2]
    installed = [s for s,items in out.items() if any(o['kind'] in CHECKS for o in items)]
    completed,pending = [],[]
    for batch in batches:
        ids = [q['id'] for q in batch]
        need(ids and len(ids)==len(set(ids)),'missing or duplicate measurement clock')
        if any(i in by for i in ids):
            need(not pending and all(i in by for i in ids),'out-of-order or partial metric batch')
            rebuilt,missing,_ = TW._replay(project,home,graph,batch,[])
            need(rebuilt==project and not missing,'altered aggregate measurement order')
            completed.extend(ids)
        elif not pending:
            pending = batch
    need(completed==installed,'hidden or reordered source visibility or occlusion proof')
    doc = TW.DG.extend(project,pending,home)['project'] if pending else project
    return doc,pending,completed


def held_shadow_plan(project,home,graph,z,scene,profile,package,batches,refs,groups,designs,F,
                     pins,*,replay=None):
    """Project the remaining directional-shadow obligations, never an executable recipe.

    Only after_metrics supplies current signed pins. Even a matching replay here
    cannot qualify an observer, measure transfer or authorize paint.
    """
    need(graph==PC.project_structure(project,R.RUN.PL.POLICY,PC.ROOT,home),
         'changed shadow project graph')
    by,out,_,_,selected,guards = graph
    proposals,frames = _orders(graph,z,scene,profile,package,batches,refs,groups,designs,F)
    visibility = _visibility_requests(graph,scene,frames)
    proposals.append(visibility)
    ordered = [q['id'] for batch in proposals for q in batch]
    need(ordered and all(i in by for i in ordered),'missing native shadow stage')
    doc,pending,complete = _replay(project,home,graph,proposals)
    need(doc==project and not pending and complete==ordered,'incomplete shadow measurement graph')
    owners,kinds = _owners(graph)

    def pin(i):
        p = A.D.SP.pin_shape(pins.get(i),kinds[i])
        need(p['id']==i,'substituted shadow evidence')
        return p

    # Bind every measurement and selected source, including the actor references
    # behind each physical light. No artifact body or private path is returned.
    evidence = PC.digest([[pin(i),*[pin(j) for j in selected[i]]] for i in ordered])
    pairs = {}
    for clock,ask,proof in zip(frames,visibility[::2],visibility[1::2],strict=True):
        parents = frames[clock]
        request,aid = ask['id'],proof['id']
        result = SSR._pair(project['stages'],parents,by[request]['makes'][0])
        need(result==by[aid]['makes'][0] and list(selected[aid])==[*parents,request]
             and [kinds[i] for i in selected[aid]]==SSV.NATIVE_ROLES,
             'foreign or stale native shadow visibility pair')
        pairs[clock] = (pin(parents[1]),pin(aid))

    # The ordinary require_style consumer needs one NOC and one visibility
    # proof per distinct rate of this exact design, including shared ticks.
    targets,missing = R.S._targets(scene,groups,designs,F)
    need(targets and not missing,'incomplete directional shadow designs')
    bindings = []
    seen = set()
    for design_id,uses in targets.items():
        sid = owners[design_id]
        source, = out[sid]
        design_pin = pin(design_id)
        need(source.get('source') and source['kind']==R.S.OA.DESIGN
             and source['hash']==design_pin['sha256'] and not selected[sid] and not guards[sid],
             'original pinned shadow design required')
        key = uses[0]['shot'],uses[0]['i'],uses[0]['layer']
        layer,expected = groups[key]
        i,design = designs[key]
        need(i==design_id and PC.canon(expected)==PC.canon(uses)
             and len({u['rate'] for u in uses})==len(uses),'wrong shadow source or shared clock')
        design_scope = PC.digest([design_pin,design,layer])
        rows = []
        for u in uses:
            clock = int(u['rate']),u['shot'],u['i']
            need(clock in pairs and (design_id,clock) not in seen,'missing or repeated shadow use')
            seen.add((design_id,clock))
            depth,visibility_pin = pairs[clock]
            rows.append(dict(fps=clock[0],frame=u['n'],i=u['i'],
                             occlusion_pin_sha256=PC.digest(depth),
                             visibility_pin_sha256=PC.digest(visibility_pin),
                             binding_sha256=PC.digest([design_scope,u,depth,visibility_pin,evidence])))
        bindings.append(dict(design_scope_sha256=design_scope,uses=rows))
    need({clock for _,clock in seen}==pairs.keys(),'unassigned native shadow visibility')
    held = dict(status='HELD',project_sha256=PC.digest(project),evidence_sha256=evidence,
                bindings=bindings,qualified=False,paint_authorized=False,production_release=False)
    need(replay is None or PC.canon(replay)==PC.canon(held),'changed shadow bindings or evidence')
    return held


def after_metrics(m,project,home,base_sha,stages,graph,scope,orders,z,F,groups,designs,
                  package,batches,refs,ids,pins,holds):
    """Inside the signed receiver continuation. No measurement, signing or painting."""
    phase = 'Current independent receiver, calibrated actor and approved source evidence required.'
    try:
        A.MA.active(A.MODE)
        home = Path(home).resolve()
        scene, = orders['scenes']
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha) and holds
             and project['render_mode']=='ordinary-prop' and scope['project_sha256']==PC.digest(project)
             and graph==PC.project_structure(project,R.RUN.PL.POLICY,PC.ROOT,home)
             and A._current(m,project,base_sha,stages,graph,ids)==pins,phase)
        row, = scope[TW.TP.FIELD]
        TW.TP._match_scene(row,scene,orders['profile'])
        need(all(row[k]==z[k] for k in ('scene','plan','stage','motion','camera')),phase)
        metrics = {q['id'] for group in batches.values() for q in group}
        need({package,z['render_request'],*refs.values(),*metrics}<=set(ids),
             'unverified package, receiver or calibrated actor measurement')
        proposals,frames = _orders(graph,z,scene,orders['profile'],package,batches,refs,groups,designs,F)
        by,out = graph[:2]
        existing = [s for s,items in out.items() if any(o['kind'] in CHECKS for o in items)]
        need(not any(o['kind']==SSV.INTENT for rows in out.values() for o in rows),
             'supplied visibility input cannot replace a native signed response')
        visibility = []
        if all(q['id'] in by for batch in proposals for q in batch):
            visibility = _visibility_requests(graph,scene,frames)
            proposals.append(visibility)
        need(set(existing)<=set(scope['auxiliary']),'unbound optical measurements or requests')
        required = list(dict.fromkeys([*ids,z['camera'],z['picture'],z['light'],
                                      z['prop_layer_scope'],*existing]))
        full = A._current(m,project,base_sha,stages,graph,required)
        need(all(full[i]==p for i,p in pins.items()),phase)
        for i in existing:
            for gate,rule in CHECKS[full[i]['kind']]:
                C._witness(m,i,gate,rule)
        # Reopen the actual registered request and both signed responses on
        # every successful successor. Never accept a prior proof as a response.
        for q in visibility[1::2]:
            if q['id'] in by:
                phase = 'Current owner and independent reviewer signed visibility response required.'
                ctx = A.Ctx(PC.ROOT,project,m.file(q['id']),m=m,id=q['id'])
                rec = SSV.PC.exact(m,ctx,q['id'])
                SSR.response(m,ctx,rec,q['inputs'],by[q['id']]['makes'][0])
        doc,pending,complete = _replay(project,home,graph,proposals)
        available = full.keys()|{q['id'] for q in pending}
        need(complete==existing and all(set(q['inputs'])<=available for q in pending),phase)
        detail = {}
        if not pending:
            phase = 'Complete directional shadow design and current depth and visibility pairs required.'
            detail['shadow_plan'] = held_shadow_plan(project,home,graph,z,scene,orders['profile'],
                package,batches,refs,groups,designs,F,full)
        need(A._current(m,project,base_sha,stages,graph,required)==full,phase)
        A.MA.active(A.MODE)
        if pending:
            phase = 'Independent measurements and current review required for '+pending[0]['mode']+'.'
            if pending[0]['mode']==SSR.KIND:
                phase = 'Each native shadow request requires a signed visibility response and independent measurement.'
        else:
            phase = 'Qualified visibility, material, incident light and source shadow paint remain required.'
        return doc,pending,[*holds,dict(scope=scene['scene'],reason=phase,**detail)]
    except (ValueError,TypeError,IndexError,KeyError,AttributeError,OSError,A.D.Blocked,
            R.RUN.Invalid,A.D.CEL.Hold,A.MA.Refused):
        return project,[],[*holds,dict(scope='typed-occlusion',reason=phase)]
