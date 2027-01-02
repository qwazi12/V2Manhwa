"""Declare native sound plans from the current wordless typed scene graph.

The signed continuation owns preview acceptance, current evidence and grants.
This static adapter never writes a project, generates audio or approves a role.
"""
from pathlib import Path

from studio import chapter_sound_requests as CS, department_stage_requests as DS
from studio import typed_picture_requests as TPR, typed_plan_bindings as TP
from studio import typed_scene_successor as TS, typed_wind_requests as TW

DG, PC, RUN, need = TS.DG, TS.PC, TS.RUN, TS.need
ROLE = 'sound-plan'
WIND = tuple(k.replace('_','-') for k in CS.WIND)


def batch(project,home,graph,scope,orders):
    """Return the next metadata graph, new requests and explicit prerequisite holds."""
    home = Path(home).resolve()
    profile, rows = orders['profile'], scope[TP.FIELD]
    by,out,_,_,selected,guards = graph
    need(graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home)
         and scope['project_sha256']==PC.digest(project)
         and scope['source_mode']==profile['source_mode']=='typed-text'
         and scope['audio_mode']==profile['audio_mode']=='wordless'
         and scope['rates']==profile['rates']==[24,48,60]
         and not set((ROLE,*WIND)).intersection(scope['bindings']),
         'current wordless typed local sound scope required')
    existing = {sid for sid,items in out.items() if any(o['kind']==ROLE for o in items)}
    doc,requests,waiting = TW.batch(project,home,graph,scope,orders)
    if requests or waiting:
        need(not existing,'premature sound plan before the exact wind declarations')
        return doc,requests,waiting
    need(doc==project,'wind replay changed without a declaration')
    wind = TW.bindings(graph,rows)
    setup = DS.prepare(project,home,orders,TS.W.sha(TS.PF.canon(orders)),
                       scope=(PC.canon(scope),PC.digest(scope)))
    need(not setup['bundle']['requests'] and len(rows)==len(setup['scenes'])==len(orders['scenes'])
         and set(wind)=={row['scene'] for row in rows},'incomplete ordinary scene setup')
    pending,used = [],set()
    for row,scene,report in zip(rows,orders['scenes'],setup['scenes']):
        TP._match_scene(row,scene,profile)
        local = TPR._inputs(row,report,graph,scope['bindings'])
        need(local and all(report['roles'][k]['status']=='DECLARED_NOT_APPROVED' for k in TPR.MODES),
             'current local effects intent, cuts, exposure, picture and guide required')
        req = DS.contract(scene,profile)
        order, = [o for o in scene['orders'] if o['role']==ROLE]
        current = wind[row['scene']]
        need(set(current)==set(WIND),'incomplete local wind roster')
        for k,ids in current.items():
            sid, = ids
            DS._bound_role(k,req[k],ids,graph,profile)
            need(row['motion'] in selected[sid] and not guards[sid],
                 'wind outside the current motion or unexpected guard')
        local.update(current)
        deps = DS._active(order,req,local)
        need(order['applicable'] and DS._mode(order)==ROLE and req[ROLE].mode=='production'
             and deps['guards']==['articulation@'+a for a in row['actors']]
             and all(k in local for k in deps['inputs']+deps['guards']),
             'incomplete scoped native sound plan inputs or articulation guards')
        sid = DS._params(order,scene)['output_id']
        # Replay an existing stage against its original prefix. No replacement,
        # alternate command or extra plan can satisfy the same scene order.
        prefix,prior = project,graph
        if sid in by:
            need(sid in existing and sid not in used,'duplicate or occupied local sound role')
            prefix = dict(project,stages=project['stages'][:list(by).index(sid)])
            prior = PC.project_structure(prefix,RUN.PL.POLICY,PC.ROOT,home)
        q = DS._offer(prefix,home,scene,order,req[ROLE],deps,local,prior,None)
        if sid not in by:
            pending.append(q)
        else:
            expected = DG.extend(prefix,[q],home)['project']['stages'][-1]
            need(by[sid]==expected and RUN.articulation_guard_worker(expected)==ROLE,
                 'changed local sound plan declaration')
            used.add(sid)
    need(existing==used,'unmatched or extra typed sound plan')
    doc = DG.extend(project,pending,home)['project'] if pending else project
    return doc,pending,[]
