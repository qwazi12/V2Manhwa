"""Typed one-world environment orders after signed drawing and state replay.

The local layout authoring worker requires the typed scene source authority,
not the factory design context. Neither a declaration nor an accepted cel
can stand in for the independent layout response or observed plate coverage.
"""
from pathlib import Path

from series import scene_asset_source as SA
from studio import chapter_environment_requests as ER, typed_cel_returns as R
from studio import typed_state_requests as ST

C,A,P,PC,RUN,DS,need = R.C,R.A,R.P,R.PC,R.RUN,R.C.DS,R.need
MODES = {ER.NLA.REQUEST:ER.NLA.REQUEST,ER.NLA.RESULT:ER.NLA.RESULT,
         'background-layout':ER.EJ.LAYOUT_MODE,ER.EJ.KIND:ER.EJ.KIND}
KINDS = set(MODES)


def _orders(graph,row,scene,profile):
    """Resolve original and local producers, then replay the ordinary recipe."""
    by,out,_,anc,selected,guards = graph
    owners = {o['id']:s for s,items in out.items() for o in items}
    def one(kind):
        sid, = [s for s,items in out.items() if any(o['kind']==kind for o in items)]
        o, = out[sid]
        need(not by[sid].get('diagnostic') and not o.get('source'),'draft or supplied '+kind)
        return o['id']

    authority = one(SA.SOURCE)
    source = one('story-source')
    need(owners[source]=='source-normalization' and source in selected[owners[authority]]
         and owners[authority] in anc[row['stages']['plan']]
         and RUN.coordinator_mode(by[owners[authority]])==SA.SOURCE,
         'exact original typed scene source authorization required')
    local = {key:row[key] for key in ('scene',*ER.LOCAL_ROLES)}
    evidence = {key:one(kind) for key,kind in ER.EVIDENCE_ROLES.items()}
    for key,i in evidence.items():
        lineage = anc[owners[i]]
        roles = ('plan','stage','motion') if key=='world-directives' else ER.LOCAL_ROLES
        need(all(row['stages'][k] in lineage for k in roles),
             'foreign local environment ancestry for '+key)
    rules = DS.contract(scene,profile)
    orders = {o['role']:o for o in scene['orders']}
    bound = {k:[owners[row[k]]] for k in ER.LOCAL_ROLES}
    bound.update({'source-normalized':[owners[source]],SA.SOURCE:[owners[authority]],
                  'picture':[owners[evidence['picture-plan']]],
                  'world-directives':[owners[evidence['world-directives']]],
                  'actor-tracks':[owners[evidence['actor-state-tracks']]]})
    proposals,deps = [],{}
    def add(loc,suffix,mode,ids):
        name, = [role for role,value in MODES.items() if mode==value]
        order = orders[name]
        need(loc==row['scene'] and name not in deps and order['applicable']
             and DS._mode(order)==mode and rules[name].mode=='production'
             and len(set(ids))==len(ids),'changed or ambiguous background order')
        edges = DS._active(order,rules,bound)
        if mode==ER.NLA.REQUEST:
            # The unprojected source context belongs solely to design. The
            # local NLA constructor enforces the scene-specific source record.
            need(edges['inputs'][1]=='character-source-context' and ids[1]==authority,
                 'wrong source position in ordinary layout order')
            edges['inputs'][1] = SA.SOURCE
        parents = [owners[i] for i in ids]
        need(not edges['guards'] and parents==[s for k in edges['inputs'] for s in bound[k]]
             and len(set(parents))==len(parents),'wrong typed environment order dependencies')
        params = DS._params(order,scene)
        sid = params['output_id']
        need(sid not in owners or owners[sid]==sid,'environment output alias')
        owners[sid] = sid
        bound[name] = [sid]
        deps[name] = edges
        proposals.append(dict(id=sid,mode=mode,needs=parents,inputs=ids,params=params))
        return sid

    report = ER.extend_local_requests(add,row['scene'],source,authority,local,evidence)
    need(not report['can_execute'] and not report['production_release']
         and [q['mode'] for q in proposals]==list(MODES.values()),
         'missing local environment order or unexpected authority')
    return proposals,bound,[(orders[k],deps[k]) for k in MODES],report['holds']


def batch(project,home,graph,scope,orders,batches,jobs,picture):
    """Static declaration replay only. The signed branch checks actual witnesses."""
    home = Path(home).resolve()
    by,out = graph[:2]
    scene, = orders['scenes']
    row, = scope[C.TP.FIELD]
    need(not KINDS.intersection(scope['bindings']),'global layout cannot supply a local scene')
    doc,requests,waiting = ST.global_batch(project,home,graph,scope,orders)
    need(doc==project and not requests and not waiting,'complete local and source-wide state required')
    doc,requests,_ = C.batch(project,home,graph,scope,orders,batches)
    need(doc==project and not requests,'complete drawing jobs required')
    js, = [s for s,items in out.items() if any(o['kind']==P.JOB_KIND for o in items)]
    jid = out[js][0]['id']
    planned = [*jobs['inputs'].values(),jobs['shots'],jobs['painter_model'],*jobs['packs'].values()]
    need(set(jobs['inputs'])==set(P.CEL.ROLES)
         and all(jobs['inputs'][k]['kind']==v for k,v in P.CEL.ROLES.items())
         and len(planned)==len(graph[4][js]) and {p['id'] for p in planned}==set(graph[4][js])
         and all(graph[4][js][p['id']][1]['kind']==p['kind'] and p in jobs['selected_inputs']
                 for p in planned), 'stale drawing job inputs')
    found = R.selection(graph,jid,R.coverage(scene,jobs,picture))
    need(found['returns'] and R.next_request(graph,scene,found) is None,
         'current closed drawing sequence and return set required')
    proposals,bound,checks,holds = _orders(graph,row,scene,orders['profile'])
    existing = {s for s,items in out.items() if any(o['kind'] in KINDS for o in items)}
    need(existing=={q['id'] for q in proposals if q['id'] in by}
         and existing<=set(scope['auxiliary']) and existing=={
             s for s,st in by.items() if st.get('run',[None])[-1] in MODES.values()},
         'hidden, duplicate or substituted environment work')
    waiting = [dict(scope=row['scene'],reason=reason) for reason in holds]
    doc,requests,_ = ST.TW._replay(project,home,graph,proposals,waiting)
    final = PC.project_structure(doc,RUN.PL.POLICY,PC.ROOT,home)
    for order,edges in checks:
        DS._check_edges(order,edges,bound,final)
        sid, = bound[order['role']]
        st = final[0][sid]
        need(RUN.coordinator_mode(st)==MODES[order['role']] and not st.get('diagnostic')
             and not final[5][sid],'wrong or draft native environment producer')
    first, = bound[ER.NLA.REQUEST]
    need(RUN.native_layout_source_inputs(final[0][first],doc['stages'],list(final[4][first]),home),
         'different native layout authority')
    return doc,requests,waiting


def after_returns(m,project,home,base_sha,stages,graph,scope,orders,batches):
    """Only called once after_jobs has checked every drawing and receipt."""
    phase = 'Current signed drawing returns and global state admission required.'
    try:
        A.MA.active(A.MODE)
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha),phase)
        declared = {o['id']:o for items in graph[1].values() for o in items}
        kinds = KINDS|C.KINDS|R.KINDS|ST.GLOBAL_KINDS
        ids = [i for i,o in declared.items() if o['kind'] in kinds]
        before = A._current(m,project,base_sha,stages,graph,ids)
        jid, = [i for i,o in declared.items() if o['kind']==P.JOB_KIND]
        a = R.RI.current(m,jid,P.JOB_KIND)
        jobs = R.RI.metadata(m,a)
        picture = R.RI.only(m,a,'picture-plan')
        need(jobs['inputs']['plan']==P.pin(picture) and all(
             P.pin(m.d['artifacts'][p['id']])==p for p in jobs['selected_inputs']+jobs['guard_inputs']),phase)
        phase = 'Exact local world, approved layout and current environment work required.'
        doc,requests,holds = batch(project,home,graph,scope,orders,batches,jobs,R.RI.metadata(m,picture))
        need(A._current(m,project,base_sha,stages,graph,ids)==before,phase)
        A.MA.active(A.MODE)
        if not requests:
            from studio import typed_plate_requests as plates
            return plates.after_layout(m,project,home,base_sha,stages,graph,scope,orders)
        return doc,requests,holds
    except (ValueError,KeyError,TypeError,IndexError,AttributeError,OSError,A.D.Blocked,RUN.Invalid,A.D.CEL.Hold):
        return project,[],[dict(scope='typed-composite',reason=phase)]
