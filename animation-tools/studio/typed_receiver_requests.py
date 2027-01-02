"""Typed one-scene receiver and actor metric declarations, no measurements.

Only the signed caller may advance a batch. Source package verification is
mandatory before receiver requests. Present parts require the exact registered
pose reference, never a guessed view or a substitute from another rate.
"""
from pathlib import Path

from studio import typed_shadow_requests as S, typed_wind_requests as TW
from studio import typed_cel_returns as C

PC,DS,OP,RUN,need = S.PC,S.DS,S.OP,S.RUN,S.need
EV,N,CA,MR = OP.EV,OP.N,OP.CA,OP.MR
RAW = 'optical-environment-layer'
RECEIVER = 'optical-environment-measurement'
COVER = 'optical-actor-coverage'
DEPTH = 'optical-actor-depth'
KINDS = {EV.RAW_KIND,EV.OBS_KIND,N.COVER,N.DEPTH,MR.KIND}
CHECKS = {
    EV.RAW_KIND: [('source-art','OMP-RAW')],
    EV.OBS_KIND: [('independent-depth','OMP-ENV')],
    N.COVER: [('coverage-observation',N.COVER_RULE),('independent-observer','OMP-ACTOR')],
    N.DEPTH: [('depth-observation',N.DEPTH_RULE),('independent-observer','OMP-ACTOR')],
}


def _key(o):
    return o['fps'],o['shot'],o['frames'][0],o['logical']


def _references(graph,parts,z,package):
    """Select only already-declared current derived references and the matching view set."""
    by,out,_,_,selected,guards = graph
    roles = {CA.REF:'optical-actor-reference',CA.VIEW:'optical-calibrated-pose-view',
             CA.REF_REQUEST:'optical-calibrated-reference-intent'}
    bound,refs = {},{}
    for s,items in out.items():
        for o in items:
            k = o['kind']
            if k not in roles:
                continue
            st = by[s]
            need(len(items)==1 and not guards[s] and not st.get('diagnostic')
                 and RUN.coordinator_mode(st)==k,'unexpected calibrated reference producer')
            kinds = [p['kind'] for _,p in selected[s].values()]
            need(OP.exact_roles(roles[k],kinds,native=True),'legacy or detached calibrated measurement')
            bound.setdefault(roles[k],[]).append(s)
            if k==CA.REF:
                key = _key(st['makes'][0])
                need(key in parts and key not in refs,'foreign, repeated or out-of-scope actor reference')
                raster,cel = parts[key]
                need(list(selected[s])[:6]==[z['render_request'],package,raster,cel,z['picture'],z['camera']],
                     'reference belongs to another actor layer, pose, package or camera')
                refs[key] = o['id']
    need(not PC.native_reference_request_links(by,selected,bound),'changed calibrated views or reference scope')
    return refs


def _parts(F,specs,targets):
    clocks = {(int(u['rate']),u['shot'],u['i']) for uses in targets.values() for u in uses}
    actors = {l['id']:l['actor'] for l in F['layerplan']['layers'] if l['kind']=='part'}
    parts,absent = {},set()
    for spec in specs:
        src = spec['recipe']['source']
        if src['kind']!='part':
            continue
        for u in spec['uses']:
            tick = int(u['rate']),u['shot'],u['i']
            if tick in clocks:
                key = (*tick,u['layer'])
                need(key not in parts,'duplicate native actor measurement use')
                if actors[u['layer']] not in F['movement']['samples'][u['i']]['actors']:
                    absent.add(key)
                else:
                    parts[key] = spec['id'],src['cel']['id']
    need(parts,'missing native actor rasters')
    return clocks,actors,parts,absent


def _orders(graph,z,roles,scene,profile,F,specs,groups,designs,pins,package):
    """Build exact declaration candidates. No existence, approval or signed receipt is inferred."""
    by,out = graph[:2]
    targets,_ = S._targets(scene,groups,designs,F)
    need(targets and package in by and package in pins and pins[package]['id']==package
         and pins[package]['kind']==S.EP.E.KIND
         and S._package(graph,z,roles,scene,profile,pins)['id']==package,
         'missing or wrong current local environment package')
    S._layers(graph,specs,z,roles,targets,F,pins)
    clocks,_,parts,absent = _parts(F,specs,targets)
    refs = _references(graph,parts,z,package)
    owners = {o['id']:sid for sid,items in out.items() for o in items}
    kinds = {o['id']:o['kind'] for items in out.values() for o in items}
    orders = {o['role']:o for o in scene['orders']}
    batches = {r:[] for r in (RAW,RECEIVER,COVER,DEPTH)}
    bound = {}
    def add(batch,role,key,ids):
        order = orders[role]
        mode = DS._mode(order)
        need(order['applicable'] and order['many'] and order['mode']=='production'
             and mode==OP.coordinator(role,native=True) and mode in KINDS
             and OP.exact_roles(role,[kinds[i] for i in ids],native=True),
             'changed metric department order or selected inputs')
        fps,shot,tick,logical = key
        sid = 'trm-'+PC.digest([order['id'],order['order_sha256'],key,ids])[:36]
        deps = [owners[i] for i in ids]
        need(len(set(deps))==len(ids) and all(len(out[s])==1 and not by[s].get('diagnostic')
             for s in deps if s in by) and (sid not in owners or owners[sid]==sid)
             and (sid not in by or kinds.get(sid)==mode),'ambiguous or draft metric dependency')
        params = dict(output_id=sid,fps=fps,shot=shot,i=tick,logical=logical)
        batches[batch].append(dict(id=sid,mode=mode,inputs=ids,needs=deps,params=params))
        owners[sid],kinds[sid] = sid,mode
        bound.setdefault(role,[]).append(sid)
        return sid

    def pair(role,key,ids):
        # The existing metric request looks up exactly one consumer with the
        # same ordered source roster. Neither half is valid by itself.
        intent = add(role,role+'-intent',key,ids)
        return add(role,role,key,[*ids,intent])

    rq = z['render_request']
    def chronological(key):
        return key[0],key[2],key[1],key[3:]

    for clock in sorted(clocks,key=chronological):
        key = (*clock,EV.BACKGROUND)
        raw = add(RAW,RAW,key,[rq,package])
        pair(RECEIVER,key,[rq,package,raw])
    holds = []
    if absent:
        holds.append(dict(scope=scene['scene'],reason='Independent transparent source and absence '
                          'checks required for '+str(len(absent))+' absent part uses.'))
    missing = sorted(parts.keys()-refs.keys(),key=chronological)
    if missing:
        fps,shot,i,layer = missing[0]
        holds.append(dict(scope=scene['scene'],fps=fps,shot=shot,i=i,layer=layer,
            reason='Current independently calibrated actor references required for '
                   +str(len(missing))+' part uses. No source view or physical absence is inferred.'))
    if not missing and not absent:
        for key in sorted(parts,key=chronological):
            raster,_ = parts[key]
            ref = refs[key]
            coverage = pair(COVER,key,[rq,raster,z['picture'],package,ref])
            pair(DEPTH,key,[rq,raster,coverage,package,ref])
    return batches,bound,refs,holds


def _replay(project,home,graph,batches,bound):
    """Replay complete batches. Offer only orders whose direct inputs already exist."""
    by,out = graph[:2]
    owned = {s for s,items in out.items() if any(o['kind'] in KINDS for o in items)}
    complete = set()
    pending = []
    for batch in batches.values():
        if not batch:
            continue
        ids = {r['id'] for r in batch}
        need(len(ids)==len(batch) and (not ids.intersection(by) or ids<=owned),
             'incomplete metric roster or dangling measurement request')
        if ids<=owned:
            rebuilt,missing,_ = TW._replay(project,home,graph,batch,[])
            need(rebuilt==project and not missing,'changed measurement order')
            complete.update(ids)
        elif all(s in by or s in ids for r in batch for s in r['needs']):
            pending.extend(batch)
    need(owned==complete,'unsolicited or stale metric request or result')
    doc = TW.DG.extend(project,pending,home)['project'] if pending else project
    g = PC.project_structure(doc,RUN.PL.POLICY,PC.ROOT,home) if pending else graph
    bindings = {r:[s for s in ids if s in g[0]] for r,ids in bound.items()}
    need(not PC.native_metric_request_links(g[0],g[4],bindings),
         'measurement consumer does not match exact native request scope')
    return doc,pending,complete


def after_package(m,project,home,base_sha,stages,graph,scope,orders,roles,z,F,specs,groups,
                  designs,ids,pins,package,holds):
    """Continue only after the source package was checked in typed_shadow_requests."""
    A = C.A
    phase = 'Current signed package, actor rasters and independently approved source layers required.'
    try:
        A.MA.active(A.MODE)
        home = Path(home).resolve()
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha) and package in ids
             and PC.digest(project)==scope['project_sha256'] and package in scope['auxiliary']
             and graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
             and project['render_mode']=='ordinary-prop' and holds,phase)
        scene, = orders['scenes']
        row, = scope[TW.TP.FIELD]
        TW.TP._match_scene(row,scene,orders['profile'])
        need(all(z[k]==row[k] for k in ('scene','plan','stage','motion','camera')),phase)
        phase = 'Exact receiver clocks, selected native actor drawings and current pose references required.'
        batches,bound,refs,extra = _orders(graph,z,roles,scene,orders['profile'],F,specs,
                                           groups,designs,pins,package)
        phase = 'Incomplete or changed receiver or actor measurement orders.'
        doc,pending,complete = _replay(project,home,graph,batches,bound)
        phase = 'Current source and independent measurement witnesses required for all existing orders.'
        required = list(dict.fromkeys([*ids,*sorted(complete),*sorted(refs.values())]))
        full = A._current(m,project,base_sha,stages,graph,required)
        reference_stages = {s for s,items in graph[1].items() if any(o['kind']==CA.REF for o in items)}
        need(all(full[i]==p for i,p in pins.items())
             and (complete|reference_stages)<=set(scope['auxiliary']),phase)
        for i in refs.values():
            C._witness(m,i,'calibrated-surface-proof','OCA-REPLAY')
        for i in sorted(complete):
            kind = full[i]['kind']
            if kind==MR.KIND:
                C._witness(m,i,'metric-request','OMW-REQUEST-01')
            else:
                C._witness(m,i,'optical-metric-writer','OMW-WRITER')
                for gate,rule in CHECKS[kind]:
                    C._witness(m,i,gate,rule)
        need(A._current(m,project,base_sha,stages,graph,required)==full,phase)
        A.MA.active(A.MODE)
        # Complete the ordinary receiver measurements first. Never use a
        # declared reference alone to advance a coverage or depth order.
        from studio import typed_calibrated_requests as TC
        if not pending or refs or any(o['kind'] in TC.ROLES for items in graph[1].values() for o in items):
            phase = TC.MISSING
            targets,_ = S._targets(scene,groups,designs,F)
            _,actors,parts,absent = _parts(F,specs,targets)
            if absent:
                return project,[],[*holds,*extra]
            doc2,asks = TC.current(m,project,home,base_sha,stages,graph,scope,scene,orders['profile'],
                                   z,package,parts,actors,required,full)
            if asks:
                need(not refs and not pending,'calibrated references must precede actor measurements')
                return doc2,asks,[*holds,*extra,dict(scope=scene['scene'],
                    reason='Current independent calibrated responses required for '+asks[0]['mode']+'.')]
            need(refs.keys()==parts.keys(),'missing signed calibrated references')
        if pending:
            phase = 'Native receiver and actor orders require independent measured returns and signed review.'
        elif not extra:
            from studio import typed_occlusion_requests as O
            return O.after_metrics(m,project,home,base_sha,stages,graph,scope,orders,z,F,groups,designs,
                                   package,batches,refs,required,full,holds)
        else:
            phase = 'Complete calibrated receiver and actor measurements and native occlusion remain required.'
        return doc,pending,[*holds,*extra,dict(scope=scene['scene'],reason=phase)]
    except (ValueError,TypeError,IndexError,KeyError,AttributeError,OSError,A.D.Blocked,
            RUN.Invalid,A.D.CEL.Hold,A.MA.Refused):
        return project,[],[*holds,dict(scope='typed-receiver',reason=phase)]
