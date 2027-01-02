"""Projected typed performance and reaction orders after measured backgrounds.

The original design plan keeps its own performance record. Only the separate
ordinary scene plan can establish current local actor response obligations.
No grants, independent decisions or rendering are produced here.
"""
from collections import Counter
from pathlib import Path

from motion import source_performance as P
from world import source_reaction_scope as R
from studio import production_contract as PC, run as RUN, scene_ordinary_plan as OP
from studio import typed_audio_intent as TAI, typed_stage_requests as TS

need = PC.need
ORIGINAL = 'auto-'+P.KIND
ROOTS = ['source-normalization','reading-normalization',TAI.ROOTS[0]]
ACTOR = {'actor-plan':'actor-state-plan','actor-tracks':'actor-state-tracks',
         'actor-visibility':'actor-visibility'}


def _identity(mode,inputs):
    return 'tpr-'+PC.digest([mode,inputs])[:32]


def local_stage(by):
    """The only performance stage that can coexist with the factory record.

    Used during original plan discovery, before the full scope is available.
    Do not call scope reconstruction here. Its own verifier calls this check.
    """
    extra = [s for s,st in by.items() if s!=ORIGINAL and
             (st.get('run',[None])[-1]==P.KIND or
              any(o['kind']==P.KIND for o in st.get('makes',())))]
    if not extra:
        return None
    plans = [st for st in by.values() if st.get('run',[None])[-1]==OP.MODE]
    need(len(extra)==len(plans)==1 and ORIGINAL in by,'ambiguous local performance or missing original')
    plan, = plans
    original = by[ORIGINAL]
    need(RUN.coordinator_mode(plan)==OP.MODE and not plan.get('diagnostic')
         and len(plan['makes'])==len(plan['inputs'])==1 and not plan.get('guard_inputs')
         and original['needs'][1:]==ROOTS and original['needs'][0]!=plan['id']
         and RUN.coordinator_mode(original)==P.KIND,
         'distinct factory and projected performance plans required')
    pi = plan['makes'][0]['id']
    inputs = [pi,*original['inputs'][1:]]
    sid = _identity(P.KIND,inputs)
    need(extra==[sid] and pi!=original['inputs'][0] and plan['makes']==[OP.declaration(pi)]
         and by[sid]==dict(id=sid,department='planning',needs=[plan['id'],*ROOTS],
                inputs=inputs,guard_inputs=[],run=['{py}',P.WORKER,P.KIND],
                makes=[P.declaration(P.KIND,sid)],retries=0)
         and RUN.coordinator_mode(by[sid])==P.KIND,'foreign projected performance declaration')
    return sid


def _orders(graph,row,scene,profile,geometry):
    """Use the scene's mandatory input order and complete selected cast."""
    by,out,_,anc,selected,_ = graph
    from studio import department_stage_requests as DS
    from studio import typed_plan_bindings as TP
    TP._match_scene(row,scene,profile)
    rules = DS.contract(scene,profile)
    records = {o['role']:o for o in scene['orders']}
    local = {k:[row['stages'][k]] for k in ('plan','stage','motion')}
    for key,kind in ACTOR.items():
        sid, = [s for s,items in out.items() if any(o['kind']==kind for o in items)]
        local[key] = [sid]
    plan,stage,motion = [local[k][0] for k in ('plan','stage','motion')]
    need(profile['source_mode']=='typed-text' and profile['audio_mode']=='wordless'
         and profile['character_mode']=='native-generated' and profile['rates']==[24,48,60]
         and ORIGINAL in by and by[ORIGINAL]['needs'][1:]==ROOTS
         and plan!=by[ORIGINAL]['needs'][0] and RUN.coordinator_mode(by[plan])==OP.MODE
         and [out[s][0]['id'] for s in (plan,stage,motion)]==[row[k] for k in ('plan','stage','motion')]
         and {plan,stage,motion}<=anc[local['actor-plan'][0]]
         and motion in anc[local['actor-visibility'][0]]
         and set(selected[local['actor-tracks'][0]])=={row['plan'],row['stage'],row['motion'],
             out[local['actor-plan'][0]][0]['id'],out[local['actor-visibility'][0]][0]['id']},
         'complete current ordinary scene and native actor state required')
    local.update({k:[s] for k,s in zip(('source-normalized','reading-comparison','audio-intent'),ROOTS)})
    for actor in row['actors']:
        key = 'skeleton@'+actor
        rig, = geometry[key]
        need(out[rig][0]['kind']=='skeleton' and
             out[rig][0]['id'] in selected[local['actor-visibility'][0]],
             'actor rig absent from projected visibility')
        local[key] = [rig]
    requests = []
    for mode in (P.KIND,R.MODE):
        order = records[mode]
        deps = DS._active(order,rules,local)
        need(order['applicable'] and DS._mode(order)==mode and rules[mode].mode=='production'
             and deps['inputs']==list(rules[mode].direct) and not deps['guards'],
             'different projected performance or reaction order')
        parents = [s for k in deps['inputs'] for s in local[k]]
        projected = local.get(P.KIND,[])
        ids = [s if s in projected else out[s][0]['id'] for s in parents]
        kinds = [P.KIND if s in projected else out[s][0]['kind'] for s in parents]
        need(Counter(kinds)==Counter(dict(rules[mode].exact_parent_kinds))
             and len(set(parents))==len(ids)==len(set(ids)) and all(
             len(out[s])==1 and not by[s].get('diagnostic') for s in parents if s in by),
             'repeated or draft performance inputs')
        sid = _identity(mode,ids)
        local[mode] = [sid]
        requests.append(dict(id=sid,mode=mode,needs=parents,inputs=ids,params=dict(output_id=sid)))
    perf,reaction = requests
    need(perf['inputs']==[row['plan'],*by[ORIGINAL]['inputs'][1:]]
         and reaction['inputs'][:5]==[*perf['inputs'],perf['id']],
         'foreign source or original design performance in local response')
    present = local_stage(by)
    need(present==(perf['id'] if perf['id'] in by else None),'occupied local performance role')
    matches = [s for s,st in by.items() if st.get('run',[None])[-1]==R.MODE
               or any(o['kind']==R.KIND for o in out[s])]
    need(matches==([reaction['id']] if reaction['id'] in by else []) and (not matches or present),
         'unexpected duplicate or premature local reaction')
    return requests


def _witness(m,sid,gate,version,rules):
    import gateset as GS
    record = m.d['artifacts'][sid]
    rows = GS.witness_rows(m,sid,record['version'],record['fp'],gate,version)
    need(rows and sorted((x['rule'],x['verdict']) for x in rows)==[(r,'PASS') for r in rules],
         'missing, unresolved or stale '+gate+' witness')


def after_plates(m,project,home,base_sha,stages,graph,scope,orders,roles):
    """Only after the ordinary signed plate and all-rate observation replay."""
    from studio import typed_preview_acceptance as A, typed_state_requests as ST
    from studio import typed_plan_bindings as TP
    phase = 'Current signed original grant and measured scene backgrounds required.'
    try:
        A.MA.active(A.MODE)
        home = Path(home).resolve()
        need(type(m) is A.D.Manifest and m.trust==A.MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha)
             and PC.digest(project)==scope['project_sha256']
             and graph==PC.project_structure(project,RUN.PL.POLICY,PC.ROOT,home),phase)
        by,out = graph[:2]
        row, = scope[TP.FIELD]
        scene, = orders['scenes']
        phase = 'Current projected native state, original performance and one typed scene required.'
        need(ST.global_batch(project,home,graph,scope,orders)==(project,[],[])
             and scope['bindings'][P.KIND]==[ORIGINAL] and R.KIND not in scope['bindings'],phase)
        TS.verify_performance(project,by[ORIGINAL])
        TAI.verify_scope(project,scope,home,by,out)
        geometry = TP._geometry(row,graph,scope['bindings'])
        requests = _orders(graph,row,scene,orders['profile'],geometry)
        perf,reaction = [q['id'] for q in requests]
        obs = roles['background_observation']
        os, = [s for s,items in out.items() if any(o['kind']=='background-observation' for o in items)]
        need(out[os][0]['id']==obs and all(s in scope['auxiliary'] and list(by).index(os)<list(by).index(s)
             for s in (perf,reaction) if s in by),'stale or hidden projected performance')
        doc,pending,_ = ST.TW._replay(project,home,graph,requests,[])
        phase = 'Approved original performance and measured local actor and background evidence required.'
        ids = sorted({obs,ORIGINAL,TAI.KIND,*[i for i in requests[1]['inputs'] if i!=perf],
                      *[s for s in (perf,reaction) if s in by]})
        pins = A._current(m,project,base_sha,stages,graph,ids)
        need(A.NRS.witness_default(m,obs,'production-visual'),phase)
        _witness(m,ORIGINAL,'source-performance',P.RULES,['SPREQ-01'])
        phase = 'Independent performance and resolved directed reaction evidence required.'
        if perf in by:
            _witness(m,perf,'source-performance',P.RULES,['SPREQ-01'])
        if reaction in by:
            _witness(m,reaction,'reaction-scope',R.RULES,['REACT-SCOPE-01','REACT-SCOPE-02'])
        need(A._current(m,project,base_sha,stages,graph,ids)==pins,phase)
        A.MA.active(A.MODE)
        if not pending:
            from studio import typed_render_requests as render
            return render.after_performance(m,project,home,base_sha,stages,graph,scope,orders,
                                            roles,perf,reaction)
        return doc,pending,[dict(scope=row['scene'],reason=phase)]
    except (ValueError,TypeError,KeyError,IndexError,AttributeError,OSError,A.D.Blocked,
            RUN.Invalid,A.D.CEL.Hold,A.MA.Refused):
        return project,[],[dict(scope='typed-performance',reason=phase)]
