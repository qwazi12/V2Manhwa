"""Declare and replay native sound roles for the current wordless typed scene.

The signed continuation owns preview acceptance, current evidence and grants.
This adapter never writes a project, generates audio or approves a role.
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
    # The world and sound recipes must consume the very same freshly
    # checked orders. Never reuse setup across calls or projects.
    need(len(rows)==len(orders['scenes'])==1,'one exact typed scene graph required for wind')
    setup = DS.prepare(project,home,orders,TS.W.sha(TS.PF.canon(orders)),
                       scope=(PC.canon(scope),PC.digest(scope)))
    doc,requests,waiting = TW._world(project,home,graph,scope,orders,setup)
    if requests or waiting:
        need(not existing,'premature sound plan before the exact wind declarations')
        return doc,requests,waiting
    need(doc==project,'wind replay changed without a declaration')
    wind = TW.bindings(graph,rows)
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


MIX_KINDS = {*CS.SC.STEMS.values(),CS.LM.KIND,CS.A.KIND,*CS.MIX.MODES}


def _mix_requests(project,home,graph,row):
    """Replay the scoped plan's exact typed selections into the native recipes."""
    by,outputs,_,_,selected,guards = graph
    out = dict(outputs)
    owners = {o['id']:(s,o) for s,items in out.items() for o in items}
    source,reading,original = (out[s][0]['id'] for s in
                               ('source-normalization','reading-normalization',TS.TAI.ROOTS[0]))
    plan, = [s for s,items in out.items() if any(o['kind']==ROLE for o in items)]
    direct = list(selected[plan])
    roles = dict(zip(CS.PLAN,direct))
    shot = owners[roles['shot_plan']][0]
    intent = list(selected[shot])[-1]
    audio = owners[intent][0]
    need(roles['motion']==row['motion'] and out[plan][0]['id']==plan
         and list(selected[shot])==[row['plan'],row['stage'],row['motion'],intent]
         and list(selected[audio])==[row['runtime_plan'],original]
         and RUN.coordinator_mode(by[audio])==CS.LA.KIND
         and owners[row['runtime_plan']][1]['kind']==CS.LA.runtime_kind(CS.LA.KIND),
         'foreign typed runtime, source or local audio intent')
    local = dict(row,**roles,audio_intent=intent,rigs=direct[len(CS.PLAN):],
                 articulations=list(guards[plan]))
    requests = []

    def add(scope,label,mode,ids,guard=(),params=None):
        if mode==ROLE:
            need(ids==direct and list(guard)==list(guards[plan]),'different scoped sound plan')
            return plan
        sid = 'ts-'+PC.digest([plan,scope,label,ids,list(guard)])[:36]
        all_ids = [*ids,*guard]
        deps = list(dict.fromkeys(owners[i][0] for i in all_ids))
        need(len(set(all_ids))==len(all_ids) and {o['id'] for s in deps for o in out[s]}==set(all_ids)
             and sid not in out and sid not in owners,'aliased or incomplete typed sound declaration')
        if mode=='sound-stems':
            return CS._register_stems(CS.LA.KIND,sid,ids,guard,params,deps,project,home,PC.ROOT,
                                      requests,owners,out,selected,guards)
        params = dict(output_id=sid)
        _,_,makes = DG.declaration(mode,sid,params)
        need(len(makes)==1 and makes[0]['kind']==mode and mode in MIX_KINDS,
             'foreign local or global sound worker')
        out[sid] = makes
        owners[sid] = (sid,makes[0])
        requests.append(dict(id=sid,mode=mode,needs=deps,inputs=ids,params=params))
        return sid

    effects = CS.extend_local_requests(add,row['scene'],source,reading,local)
    need(not effects['holds'] and effects['roles']['sound_plan']==plan,'incomplete local sound inputs')
    local.update(effects['roles'])
    mix = CS._global_requests(add,[source,reading],original,[local],
                              expected_scenes=[row['scene']],spoken=False)
    need(not mix['holds'] and [q['mode'] for q in requests]==
         ['sound-stems',CS.LM.MODE,CS.A.MODE,CS.MIX.PCM,CS.MIX.MASTER],
         'incomplete typed sound admission or master')
    keys = ('scene','runtime_plan','plan','stage','motion','shot_plan','audio_intent',*effects['roles'])
    return requests,dict(local={k:local[k] for k in keys},global_roles=mix['roles'],
                         can_execute=False,production_release=False)


def _mix_batch(project,home,graph,scope,orders):
    """Propose an unexecuted wordless mix after the complete current plan.

    Rebuild even a partial existing sequence from the original input graph.
    No declaration substitutes for registered listening or source approval.
    """
    doc,pending,waiting = batch(project,home,graph,scope,orders)
    existing = [s for s,items in graph[1].items() if any(o['kind'] in MIX_KINDS for o in items)]
    if pending or waiting:
        need(not existing,'premature mix before current sound plan')
        return doc,pending,waiting,None
    row, = scope[TP.FIELD]
    if scope['sound_mode']!='procedural':
        need(not existing,'procedural sound cannot replace the selected sound mode')
        return project,[],[dict(scope=row['scene'],reason='Current local sound package and rights required.')],None
    stages = project['stages']
    prefix,prior = project,graph
    if existing:
        index = list(graph[0]).index(existing[0])
        prefix = dict(project,stages=stages[:index])
        prior = PC.project_structure(prefix,RUN.PL.POLICY,PC.ROOT,home)
    requests,record = _mix_requests(prefix,home,prior,row)
    rebuilt = DG.extend(prefix,requests,home)['project']
    expected = rebuilt['stages'][len(prefix['stages']):]
    n = len(existing)
    need(existing==[st['id'] for st in expected[:n]]
         and all(graph[0][st['id']]==st for st in expected[:n])
         and all(RUN.coordinator_mode(st)==q['mode'] and not st.get('diagnostic')
                 for st,q in zip(expected,requests)), 'changed, repeated or out-of-order sound producer')
    if not existing:
        return rebuilt,requests,[],None
    pending = requests[n:]
    doc = DG.extend(project,pending,home)['project'] if pending else project
    return doc,pending,[],None if pending else record


def mix_batch(project,home,graph,scope,orders):
    """Keep declaration planning separate from receipt and listening replay."""
    return _mix_batch(project,home,graph,scope,orders)[:3]


def record_bindings(project,home,graph,scope,orders):
    """Recover the precise existing sound declarations. No claim of approval."""
    doc,pending,holds,record = _mix_batch(project,home,graph,scope,orders)
    need(doc==project and not pending and not holds and record is not None,
         'complete native sound declarations required')
    return record


def _check_clocks(record,row,pins,admission,master):
    """Bind the admitted source scene and listened master to one editorial range."""
    local,roles = record['local'],record['global_roles']
    lo,hi = row['native_range']
    need(lo==0 and hi>0 and row['scene']==local['scene'] and not admission['cuts']
         and len(admission['scenes'])==1 and 'origin' not in admission and 'origin' not in master
         and PC.hash_ok(admission['join_sha256']) and admission['actual_mix_verified'] is False,
         'one complete typed wordless scene required')
    clocks = dict(global_native_range=[lo,hi],global_samples=[0,hi*200])
    common = dict(**clocks,sample_rate=48000,channels=2,rates=[24,48,60],
                  original_narrator=None,production_release=False)
    for key in ('source','reading','source_event','source_scope_sha256','join_sha256'):
        common[key] = admission[key]
    scene = admission['scenes'][0]
    expected = dict(**clocks,scene=row['scene'],location=row['location'],
                    source_plan_sha256=row['source_plan_sha256'],ordinary_plan=pins[local['plan']],
                    native_motion=pins[local['motion']],local_audio_intent=pins[local['audio_intent']],
                    local_effects_master=pins[local['effects_master']])
    need(PC.canon({k:scene[k] for k in expected})==PC.canon(expected)
         and PC.canon({k:admission[k] for k in common})==PC.canon(common),
         'wrong exact scene, plan, motion, intent or sample range')
    CS.MIX.selected_check(admission,[pins[local['sound_stems'][CS.EFFECTS]]])
    expected = dict(**common,format=CS.MIX.rules(CS.MIX.MASTER),
                    authority='CURRENT_APPROVED_GLOBAL_SCENE_PCM_AND_INDEPENDENT_LISTENING_ONLY_NO_MUX_OR_RELEASE',
                    admission=pins[roles['audio_admission']],pcm=pins[roles['audio_pcm']],
                    scene_clocks=[dict(**clocks,scene=row['scene'],effects_master=pins[local['effects_master']])],
                    actual_mix_verified=True)
    need(PC.canon({k:master[k] for k in expected})==PC.canon(expected),
         'different source, local master, global mix or playback clock')


def current_record(m,project,home,base_sha,stages,graph,scope,orders):
    """Only under the signed typed continuation after every sound stage returns.

    Require the registered worker witnesses for media. Reopen only pinned JSON,
    replay source admission and match the two independent signed reviews.
    """
    from studio import typed_preview_acceptance as PA, typed_scene_discovery as SD
    need(type(m) is PA.D.Manifest and m.trust==PA.MA.SG.PINNED.resolve()
         and m.project==project['name'] and PC.hash_ok(base_sha),'signed typed sound scope required')
    PA.MA.active(PA.MODE)
    record = record_bindings(project,home,graph,scope,orders)
    local,roles = record['local'],record['global_roles']
    row, = scope[TP.FIELD]
    aid,pcm,mid = (roles[k] for k in ('audio_admission','audio_pcm','audio_master'))
    intent,effects = local['audio_intent'],local['effects_master']
    bound = [i for k,i in local.items() if k not in ('scene','sound_stems')]
    ids = [*roles.values(),*bound,*local['sound_stems'].values()]
    pins = PA._current(m,project,base_sha,stages,graph,ids)
    for i,gate in ((effects,'scene-local-effects-master'),(aid,'global-audio-admission'),
                   (pcm,'global-audio-pcm'),(mid,'global-audio-master')):
        need(PA.NRS.witness_default(m,i,gate),'missing current sound worker evidence')
    CS.LA.current_scope(m,PC.ROOT,project,intent,local['plan'])
    A,M = CS.A,CS.MIX

    def read(i,mode):
        return PC.strict(SD._read(m,i,pins[i],mode)['raw'])

    with PA.MA.stage_scope(m,project,A.I.MODE,A.I.declaration(intent)):
        li = read(intent,A.I.MODE)
    with PA.MA.stage_scope(m,project,CS.LM.MODE,CS.LM.declaration(effects)):
        lm = read(effects,CS.LM.MODE)
    with PA.MA.stage_scope(m,project,A.MODE,A.declaration(aid)):
        src,rd,ai = (graph[1][s][0]['id'] for s in
                     ('source-normalization','reading-normalization',TS.TAI.ROOTS[0]))
        expected = A.source_scope(read(src,A.MODE),read(rd,A.MODE),read(ai,A.MODE),
            pins[src],pins[rd],pins[ai],m.d['source']['event'],TS.W.sha(TS.W.canon(m.source_scope())),
            [dict(intent=li,intent_pin=pins[intent],master=lm,master_pin=pins[effects],
                  motion=pins[local['motion']],effects=pins[local['sound_stems'][CS.EFFECTS]],
                  plan=pins[local['plan']])])
        admission = read(aid,A.MODE)
        need(PC.canon(admission)==PC.canon(expected),'different current global sound admission or cues')
        transition = M.transition(m,aid,admission,pins[aid])
    with PA.MA.stage_scope(m,project,M.MASTER,M.declaration(M.MASTER,mid)):
        master = read(mid,M.MASTER)
        _check_clocks(record,row,pins,admission,master)
        verdict = m.verdict(pcm,M.LISTEN,M.LISTEN_RULES)
        need(verdict and verdict['verdict']=='PASS' and len(verdict['evidence'])==1,
             'independent signed global listening required')
        evidence = M.listening_witness(admission,pins[aid],master['pcm_measurement'],pins[pcm],
                                       transition,verdict['evidence'][0]['witness']['review'])
        listener = A.independent(m,pcm,M.LISTEN,M.LISTEN_RULES,evidence)
        need(master['independent_listening']==listener and master['transition_review']==transition,
             'different global sound reviews')
    need(PA._current(m,project,base_sha,stages,graph,ids)==pins,'sound inputs changed during review')
    PA.MA.active(PA.MODE)
    return dict(record,pins={i:pins[i] for i in ids})
