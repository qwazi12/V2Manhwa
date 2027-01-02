"""Declare source-local picture plans and numerical guides after scoped exposure.

Typed shot setup has already matched the original cuts, authorization boundary
and existing worker declarations. Only consume current declarations. Numerical
geometry cannot substitute for preview observations, approvals or a renderer.
"""
from pathlib import Path

from finish import native_guide_worker as GW, native_picture_record as NP
from finish import scene_ordinary_visual_scope as OVS
from studio import department_graph as DG, department_stage_requests as DS
from studio import production_contract as PC, run as RUN
from studio import typed_plan_bindings as TP, typed_shot_requests as TSR

MODES = {'picture':NP.MODES[1],'guides':GW.NUMERICAL_MODE}
KINDS = {NP.KINDS[MODES['picture']],GW.NUMERICAL_KIND}
need = PC.need


def _records(graph):
    """The declared parent topology used by OVS, without files or witnesses."""
    by,out,_,_,selected,_ = graph
    return {o['id']:(None,dict(kind=o['kind'],draft=bool(by[sid].get('diagnostic')),
                               parents=[dict(id=i) for i in selected[sid]]))
            for sid,items in out.items() for o in items}


def _inputs(row,report,graph,bound):
    """Do not consume a suggested shot or xsheet still absent from this graph."""
    by,out,_,_,selected,guards = graph
    local = TP._geometry(row,graph,bound)
    for k in TSR.SLOTS:
        rec = report['roles'][k]
        if rec['status']!='DECLARED_NOT_APPROVED':
            need(rec['status'] in ('WAIT_DEPENDENCIES','DECLARATION_READY_NOT_APPROVED'),
                 'unrecognized local exposure status')
            return None
        sid, = rec['stages']
        need(rec['scene']==row['scene'] and not rec['proposal'] and not guards[sid]
             and not by[sid].get('diagnostic') and len(out[sid])==1
             and list(selected[sid])==rec['selected'],'changed local shot or exposure selection')
        local[k] = [sid]
    prior = report['shot_setup']
    audio = prior['local_audio_stage']
    shot,xs = (local[k][0] for k in TSR.SLOTS)
    sh,xi = (out[s][0]['id'] for s in (shot,xs))
    need(not TSR._prior(report,graph,row) and not prior['holds'] and not prior['private_requests']
         and prior['scene']==row['scene'] and prior['plan']==row['plan']
         and RUN.coordinator_mode(by[audio])==RUN.SCENE_LOCAL_AUDIO_INTENT_MODE
         and row['runtime_plan'] in selected[audio]
         and list(selected[shot])==[row['plan'],row['stage'],row['motion'],out[audio][0]['id']]
         and list(selected[xs])==[row['motion'],sh,row['plan']],
         'different scoped effects, cuts, motion or source')
    need(OVS.exposure_scope(_records(graph),row['motion'],xi)==
         dict(plan=row['plan'],stage=row['stage'],binding=row['actor_binding'],shots=sh),
         'ordinary local exposure does not match actor or shot ancestry')
    return local


def _attach(project,home,graph,local,scene,order,req,report):
    from studio.chapter_pipeline_requests import _reuse_lookup
    by,out,_,_,selected,guards = graph
    k = order['role']
    mode = MODES[k]
    deps = DS._active(order,req,local)
    rigs = ['skeleton@'+a for a in scene['actors']]
    joints = ['articulation@'+a for a in scene['actors']]
    expected = (['motion','camera','exposure'] if k=='picture'
                else ['stage','motion','camera','exposure','picture'])
    need(order['applicable'] and req[k].mode=='production' and DS._mode(order)==mode
         and deps['inputs']==[*expected,*rigs] and deps['guards']==joints and rigs
         and not any(deps[x] for x in ('ancestors','any_direct','any_ancestors')),
         'wrong picture or guide contract, rigs or required guard roster')
    direct = [local[key][0] for key in deps['inputs']]
    guarded = [local[key][0] for key in deps['guards']]
    need(len(set(direct+guarded))==len(direct+guarded) and
         all(len(out[s])==1 for s in direct+guarded),'aliased or ambiguous geometry input')
    ids = [out[s][0]['id'] for s in direct]
    guard_ids = [out[s][0]['id'] for s in guarded]
    params = DS._params(order,scene)
    need(params.get('scoped') is True,'scene-scoped numerical declarations required')
    q = dict(id=params['output_id'],mode=mode,inputs=ids,needs=direct+guarded,params=params)
    worker,dept,makes = DG.declaration(mode,q['id'],params)
    need(worker in req[k].workers and dept==req[k].department
         and len(makes)==1 and dict(req[k].kinds)=={makes[0]['kind']:1},'foreign numerical worker')
    old = _reuse_lookup(project,home,DG.ROOT,selected,guards)(q,worker,makes[0],guard_ids)
    rec = report['roles'][k]
    rec.pop('reason',None)
    rec.update(scene=scene['scene'],missing=[],selected=ids,guards=joints,guard_inputs=guard_ids)
    if old is None:
        need(DS._offer(project,home,scene,order,req[k],deps,local,graph,None)==q,
             'different numerical proposal')
        project = DG.extend(project,[q],home)['project']
        graph = PC.project_structure(project,RUN.PL.POLICY,DG.ROOT,home)
        sid = q['id']
        rec.update(status='DECLARATION_READY_NOT_APPROVED',proposal=q)
    else:
        sid = old['id']
        need((q['id'] not in by or sid==q['id']) and
             all(o['id']!=q['id'] or s==sid for s,items in out.items() for o in items),
             'conflicting local numerical declaration')
        rec.update(status='DECLARED_NOT_APPROVED',stages=[sid],proposal=None)
    local[k] = [sid]
    st = graph[0][sid]
    need(not st.get('diagnostic') and not RUN.media_stage(st)
         and list(graph[4][sid])==ids and set(graph[5][sid])==set(guard_ids)
         and RUN.articulation_guard_worker(st)==('picture' if k=='picture' else 'guides-numerical'),
         'untrusted numerical worker or changed articulation guard')
    DS._check_edges(order,deps,local,graph)
    report['manual_stage_types'].pop(k,None)
    return project,graph,rec['proposal']


def propose(project,home,graph,profile,scenes,local_rows,bound,reports):
    """Called after TSR.propose in DS.prepare. No assets or approvals are created."""
    home = Path(home).resolve()
    need(not set(MODES).intersection(bound) and len(scenes)==len(reports)>0
         and [s['scene'] for s in scenes]==list(local_rows),
         'singleton pictures or incomplete local scene roster')
    if len(scenes)==1:
        TSR._setup(project,home,graph,profile,bound,local_rows,scenes,reports)
    inventory = {s for s,items in graph[1].items() if any(o['kind'] in KINDS or
                 o['kind']==GW.KIND for o in items)}
    used,requests = set(),[]
    for scene,report in zip(scenes,reports):
        row = local_rows[scene['scene']]
        TP._match_scene(row,scene,profile)
        need(report['scene']==row['scene'] and report['source_plan_sha256']==row['source_plan_sha256'],
             'wrong current local report')
        req = DS.contract(scene,profile)
        local = _inputs(row,report,graph,bound)
        if local is None:
            missing = [k for k in TSR.SLOTS if report['roles'][k]['status']!='DECLARED_NOT_APPROVED']
            for k in MODES:
                report['roles'][k].update(status='WAIT_DEPENDENCIES',proposal=None,
                    missing=missing if k=='picture' else ['exposure','picture'],
                    reason='Current scene shot plan and exposure declarations required.')
            continue
        orders = {o['role']:o for o in scene['orders']}
        doc,g = project,graph
        for k in MODES:
            doc,g,q = _attach(doc,home,g,local,scene,orders[k],req,report)
            if q is None:
                sid, = local[k]
                need(sid not in used,'one numerical output cannot serve two local roles')
                used.add(sid)
            else:
                requests.append(q)
        def output(k):
            return g[1][local[k][0]][0]['id']
        geometry = OVS.geometry_scope(_records(g),row['motion'],row['camera'],output('exposure'),output('picture'))
        need(geometry and geometry['plan']==row['plan'] and geometry['stage']==row['stage']
             and geometry['binding']==row['actor_binding'] and geometry['shots']==output('shots')
             and set(geometry['rigs'])=={output('skeleton@'+a) for a in row['actors']},
             'picture or guide does not share exact ordinary geometry')
    need(used==inventory,'unmatched, repeated or foreign typed picture or guide producer')
    return requests
