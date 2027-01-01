"""Resolve source-local department orders against the existing declaration graph.

An order, an offered declaration, a registered result and a signed approval
are different things. Only the ordinary runner can establish the last two.
"""
from collections import Counter
from pathlib import Path

from finish import native_picture_record as NP
from motion import worker as W
from plan import schema as X
from studio import chapter_department_orders as DO, department_graph as DG
from studio import department_work_roster as DW, production_contract as PC
from studio import policy as PL, run as RUN

FORMAT = 'department-stage-requests-1'
need = PC.need
# Exact DG adapters for existing CLI workers without a coordinator mode.
CLI = {'shots':'shot-plan', 'exposure':NP.MODES[0], 'picture':NP.MODES[1],
       'actor-tracks':'actor-state-tracks', 'actor-visibility':'actor-visibility',
       'air-tracks':'air-tracks', 'prop-continuity-production':'prop-continuity-production',
       'sound-plan':'sound-plan', 'source-ambient-response':'source-ambient-response',
       'precipitation-contact-budget':'precipitation-contact-budget'}
TERMINAL = {'source-ambient-response','precipitation-contact-budget','prop-continuity-production'}
TYPED = ('typed-story-scene-assembly','typed-story-scene-jobs','typed-story-scene-join',
         'typed-scene-department-roster')
FRAMES = {'ordinary-prop-actor-frame-semantics','face-hand-frame-proof','native-frame-observation'}
ROOTS = {'original-design-choices':'src-scene-design-choices',
         'source':'src-story', 'reader-first':'src-reader-first', 'reader-second':'src-reader-second',
         'reader-register':'src-reader-register', 'reader-review':'src-reading-review',
         'reader-attestations':'src-reader-attestations', 'reader-roster':'src-reader-roster',
         'department-work-profile':'src-department-profile'}


def contract(scene, profile):
    """Reject even a re-sealed row with a missing mandatory predecessor."""
    req = PC.requirements(profile['source_mode'],profile['audio_mode'],scene['actors'],profile['rates'],
                          profile['sound_mode'],profile['character_mode'],profile['render_mode'])
    prefix = scene['scene'] + ':'
    names = [k for k,r in req.items() if r.department != 'character-design']
    selected_names = set(names)
    need([r['role'] for r in scene['orders']] == names and scene['character_roles'] ==
         [prefix+k for k in req if k not in selected_names], 'incomplete or reordered department roster')
    need(scene['clock']['rates'] == profile['rates'] and scene['production_blocking'] is True,
         'wrong stage clock or production claim')
    turn = DW.TURN_PENDING in scene['holds'] or any(a['verb']=='turn' for a in scene['actions'])
    seat = any(h in (DW.SEAT_PENDING,DW.SEAT_UNSUPPORTED) for h in scene['holds'])
    for row in scene['orders']:
        k = row['role']
        r = req[k]
        mode = PC.expected_coordinator(k,profile['sound_mode'],profile['audio_mode'],profile['character_mode'],
                                       profile['source_mode'],profile['render_mode'])
        guards = tuple(i for i in r.guard_direct if i != DW.TURN_AUTHORITY or turn)
        parents = dict(inputs=r.direct, guards=guards, ancestors=r.ancestors,
                       any_direct=r.any_direct, any_ancestors=r.any_ancestors)
        if r.per_request:parents['per_request']=r.per_request
        need(row['dependencies'] == {a:[prefix+i for i in items] for a,items in parents.items()},
             'changed selected inputs, guards or ancestors for '+k)
        need(row['id']==prefix+k and row['coordinator']==mode and row['rate']==r.rate
             and row['optional'] is r.optional and row['many'] is r.many and row['mode']==r.mode
             and row['department']==r.department and dict(row['kinds'])==dict(r.kinds)
             and row['exact_parent_kinds']==DW.plain(r.exact_parent_kinds)
             and row['applicable'] is ((turn or k not in DW.TURN_ROLES) and (seat or k not in DW.SEAT_ROLES))
             and PC.hash_ok(row['order_sha256']), 'changed department worker or scope '+k)
    return req


def frame_scopes(scene):
    """Local half-open shot ranges, preserving every exact editorial cut."""
    clock = scene['clock']
    start, offset = 0, clock['editorial_offset_native']
    for shot in scene['shots']:
        i, j = shot['native_range']
        need(i==start and j>i and shot['editorial_native_range']==[offset+i,offset+j],
             'gap, overlap or foreign editorial shot')
        start = j
        for rate in clock['rates']:
            step = 240//rate
            need(i%step==j%step==offset%step==0 and
                 shot['exports'][str(rate)]==[(offset+i)//step,(offset+j)//step],
                 'shot cannot be exported on the selected local clock')
            yield dict(shot=shot['id'], fps=rate, start=i, stop=j, step=step)
    need(start>0 and start+1==clock['native_samples'],'incomplete department clock')


def _mode(row):
    name = row['role']
    return row['coordinator'] or CLI.get(name) or (name if name=='native-obligation-intent' else None)


def frame_orders(row, scene):
    """Derive the exact per-frame output scope. No image or evidence is inferred."""
    name = row['role']
    need(name in FRAMES and row['many'] and row['applicable'] and
         [r for r in scene['orders'] if r['role']==name]==[row], 'wrong scene frame order')
    for part in frame_scopes(scene):
        rate, shot = part['fps'], part['shot']
        for tick in range(part['start'],part['stop'],part['step']):
            sid = 'dept-'+PC.digest([row['id'],row['order_sha256'],shot,rate,tick])[:36]
            params = dict(output_id=sid)
            if name=='ordinary-prop-actor-frame-semantics':
                params['clock']=dict(shot=shot,frame=tick//part['step'],i=tick,fps=[rate,1])
            else:
                params.update(fps=rate,shot=shot,i=tick)
            worker, dept, makes = DG.declaration(row['coordinator'],sid,params)
            need(len(makes)==1 and makes[0].get('shot')==shot and makes[0].get('fps')==rate and
                 makes[0].get('frames')==[tick,tick+1] and dept==row['department'] and
                 dict(row['kinds'])=={makes[0]['kind']:1}, 'wrong native frame declaration')
            yield dict(worker=worker, params=params, output=makes[0])


def _params(row, scene):
    name = row['role']
    # Use the source order digest, never an operator's arbitrary shot/stage IDs.
    sid = 'dept-'+PC.digest([row['id'],row['order_sha256']])[:36]
    params = dict(output_id=sid)
    if row['rate'] is not None:
        params['fps'] = row['rate']
    if name in TERMINAL:
        params['terminal_i'] = scene['clock']['native_samples']-1
    if name in ('shots','exposure','picture','actor-tracks','actor-visibility','air-tracks',
                'prop-continuity-production','sound-plan','source-continuity-requirements','guides'):
        params['scoped'] = True
    return params


def _shape(row, rule, scene):
    """Only DG supplies commands and output paths. No placeholder values."""
    mode = _mode(row)
    if not mode:
        return 'no closed graph declaration mapped to '+row['role']
    if rule.many:
        return 'exact scoped job inputs required for '+mode+' from '+', '.join(rule.any_direct or rule.direct or (row['role'],))
    params = _params(row,scene)
    sid = params['output_id']
    if mode in ('sound-stems','local-stems'):
        if mode=='sound-stems':
            files = DG.SC.STEMS
        else:
            from finish import local_sfx_package as LP
            files = LP.FILES
        params = dict(output_ids={p:sid+'-'+str(n) for n,p in enumerate(files)})
        if mode=='sound-stems':
            params['scoped'] = True
    try:
        worker, department, makes = DG.declaration(mode, sid, params)
    except (ValueError,TypeError,KeyError,ImportError,RUN.Invalid) as e:
        return 'additional exact parameters required for '+mode+' ('+str(e)[:180]+')'
    if worker not in rule.workers or department != rule.department:
        return 'registered worker or department differs from the production contract for '+mode
    if (Counter(o['kind'] for o in makes)!=Counter(dict(rule.kinds)) or
            any(o.get('fps')!=row['rate'] for o in makes)):
        return 'registered outputs or rate differ from the production contract for '+mode
    return None


def _source_graph(project, home, profile, graph):
    """Reuse the factory's named roots. No kind-only guess or draft approval."""
    by,out,_,_,selected,guards = graph
    bound = {}
    for name,sid in ROOTS.items():
        if sid not in by or (name=='original-design-choices' and
                             (profile['source_mode']!='typed-text' or profile['character_mode']!='native-generated')):
            continue
        need(len(out[sid])==1 and out[sid][0].get('source') and out[sid][0]['kind']=='data'
             and PC.hash_ok(out[sid][0]['hash']) and not by[sid].get('diagnostic'),
             'missing pinned factory root '+sid)
        bound[name] = [sid]
    need('source' in bound and 'department-work-profile' in bound, 'source and department profile roots required')
    root = out['src-department-profile'][0]
    path = Path(root['path'])
    need(path.is_relative_to(home) and path.suffix.lower()=='.json' and
         path==Path(by['src-department-profile']['files'][0]),'expected local exact department profile')
    digest, raw = W.regular(str(path),'department profile',capture=True)
    need(digest==root['hash'] and W.exact_json(raw,'department profile')==profile,
         'changed department profile')
    if profile['character_mode']!='supplied':
        # A sealed register is not the native reader commit/reveal ceremony.
        bound.pop('reader-register',None)
    if profile['source_mode']!='typed-text':
        return bound, []
    src = out['src-story'][0]['id']
    norm, read = 'source-normalization','reading-normalization'
    if norm not in by:
        need(read not in by,'reading without original source normalization')
        return bound,[]
    need(RUN.coordinator_mode(by[norm])=='normalize-source' and list(selected[norm])==[src]
         and not guards[norm], 'source normalization no longer selects the original story')
    if not by[norm].get('diagnostic'):
        bound['source-normalized']=[norm]
    if read not in by:
        return bound,[]
    roots = ['src-reader-first','src-reader-second','src-reader-register']
    roots += [sid for sid in ('src-reading-review','src-reader-attestations','reader-work-orders') if sid in by]
    from studio import reader_stage_requests as RS, reader_commit_reveal as CR
    native=RS.prepared_bindings(project, home)
    if native:
        need(profile['character_mode']!='supplied' and 'reader-work-orders' in by,
             'native reader work must match the current production profile')
        bound.update(native)
        bound['reader-work-orders']=['reader-work-orders']
    if 'reading-comparison' in native:
        roots.remove('src-reader-register')
        roots.extend(CR.BIND_KINDS)
    expected = [src,out[norm][0]['id'],*[out[sid][0]['id'] for sid in roots]]
    need(RUN.coordinator_mode(by[read])=='normalize-reading' and list(selected[read])==expected
         and not guards[read], 'foreign reader or missing independent evidence')
    # This is the source-local diagnostic route, not the global production
    # reading role. Reconstruct its existing stages or supply the missing tail.
    out = dict(out)
    pending = []
    doc = project
    for index,name in enumerate(TYPED):
        if name==TYPED[-1]:
            request=DO.typed_roster_request(doc,home,root['id'],raw)
            sid = RUN.DEPARTMENT_ROSTER_MODE
        else:
            sid = name
            deps = [norm,read] if index==0 else [TYPED[index-1]]
            request = dict(id=sid, mode=name, needs=deps, inputs=[out[d][0]['id'] for d in deps],
                           params=dict(output_id=sid))
        if sid in by:
            if request is not None:
                worker, dept, makes = DG.declaration(request['mode'],sid,request['params'])
                need(by[sid]['run']==['{py}',worker,request['mode']] and by[sid]['makes']==makes and
                     by[sid]['department']==dept and by[sid].get('diagnostic') is True and
                     list(selected[sid])==request['inputs'] and not guards[sid],
                     'changed typed department stage '+sid)
        else:
            need(request is not None and not any(o['kind']==sid for v in out.values() for o in v),
                 'ambiguous typed department stage '+sid)
            doc = DG.extend(doc,[request],home)['project']
            st = doc['stages'][-1]
            need(st.get('diagnostic') is True and not RUN.media_stage(st), 'non-diagnostic typed department')
            out[sid] = PC.source_outputs(st,home,PL.POLICY,DG.ROOT)
            pending.append(request)
    return bound, pending


def _active(row,req,bound):
    # A conditional turn cannot be waived by omitting its otherwise optional
    # role. Only the source classification in the current order can omit it.
    def active(k):
        return not req[k].optional or k in bound or k==DW.TURN_AUTHORITY
    deps = row['dependencies']
    prefix = row['id'][:-len(row['role'])]
    return {key:[i[len(prefix):] for i in ids if active(i[len(prefix):])]
            for key,ids in deps.items()}


def _bound_role(role, rule, stages, graph, profile):
    by,out,_,anc,_,_ = graph
    mode = PC.expected_coordinator(role,profile['sound_mode'],profile['audio_mode'],profile['character_mode'],
                                   profile['source_mode'],profile['render_mode'])
    for sid in stages:
        st=by[sid]
        need(Counter(o['kind'] for o in out[sid])==Counter(dict(rule.kinds)),
             'wrong registered output kinds for '+role)
        if rule.mode in ('source','supplied'):
            need('files' in st and all(PC.hash_ok(o.get('hash')) for o in out[sid]),
                 'current explicit source root required for '+role)
        else:
            need('run' in st and rule.workers and st['run'][1] in rule.workers and
                 st['department']==rule.department and bool(st.get('diagnostic'))==(rule.mode=='diagnostic'),
                 'wrong registered department producer for '+role)
            if mode is not None:
                need(RUN.coordinator_mode(st)==mode,'wrong coordinator for '+role)
            if rule.rate is not None:
                need(all(o.get('fps')==rule.rate for o in out[sid]),'wrong delivery rate for '+role)
            if rule.mode=='production':
                need(not any(by[i].get('diagnostic') for i in anc[sid]),'draft ancestry for '+role)


def _check_edges(row, deps, bound, graph):
    _,out,_,anc,selected,guards = graph
    if deps.get('per_request'):
        roles=deps['per_request']
        need(all(k in bound for k in roles),'missing observation request family')
        actual=[list(selected[i]) for i in bound[row['role']]]
        need(actual==[[out[j][0]['id']] for k in roles for j in bound[k]],
             'missing, duplicate or foreign observation request')
    for sid in bound[row['role']]:
        for key,observed in [('inputs',selected),('guards',guards)]:
            for k in deps[key]:
                need(k in bound and all(o['id'] in observed[sid] for d in bound[k] for o in out[d]),
                     'missing selected inputs or exact guards for '+row['role']+' from '+k)
        need(all(k in bound and set(bound[k])<=anc[sid] for k in deps['ancestors']),
             'missing upstream evidence for '+row['role'])


def _offer(project, home, scene, row, rule, deps, bound, graph, fixed):
    """Recheck closed selections and guards, including the runner's implicit inputs."""
    by,out,_,anc,_,_ = graph
    direct = [d for k in deps['inputs'] for d in bound[k]]
    guard = [d for k in deps['guards'] for d in bound[k]]
    need(direct and len(set(direct+guard))==len(direct+guard), 'missing or ambiguous selected and guarded roots')
    upstream = set(direct+guard).union(*(anc[s] for s in direct+guard))
    need(all(set(bound[k]) <= upstream for k in deps['ancestors']), 'wrong upstream department ancestry')
    if rule.mode=='production':
        need(not any(by[d].get('diagnostic') for d in upstream),'production depends on a draft')
    if row['role']=='sound-plan':
        from studio import chapter_sound_requests as CS
        wind = [bound[k.replace('_','-')][0] for k in CS.WIND]
        ordered = [bound['motion'][0],bound['shots'][0],*wind,
                   *[d for k in deps['inputs'] if k.startswith('skeleton@') for d in bound[k]]]
        need(Counter(ordered)==Counter(direct),'sound plan has unsupported selected roles')
        direct = ordered
    ids = [o['id'] for d in direct for o in out[d]]
    guarded = {o['id'] for d in guard for o in out[d]}
    if rule.exact_parent_kinds is not None:
        need(Counter(o['kind'] for d in direct for o in out[d])==Counter(dict(rule.exact_parent_kinds)),
             'wrong selected artifact multiplicities')
    if fixed is not None:
        need(fixed['status']=='DECLARATION_READY_NOT_APPROVED' and fixed['proposal'] is not None,
             fixed.get('detail') or fixed['status'])
        q=fixed['proposal']
        need(q['mode']==_mode(row) and q['inputs']==ids and set(q['needs'])==set(direct+guard),
             'next-metadata differs from exact selected department scope')
    else:
        params = _params(row,scene)
        q = dict(id=params['output_id'],mode=_mode(row),needs=direct+guard,inputs=ids,params=params)
    doc = DG.extend(project,[q],home)['project']
    st = doc['stages'][-1]
    need(not RUN.media_stage(st),'requires separate media authorization')
    need(st['run'][1] in rule.workers and st['department']==rule.department and
         bool(st.get('diagnostic'))==(rule.mode=='diagnostic') and
         Counter(o['kind'] for o in st['makes'])==Counter(dict(rule.kinds)) and
         all(o.get('fps')==rule.rate for o in st['makes']), 'wrong declaration kind, worker or rate')
    _,_,_,_,selected,guards = PC.project_structure(doc,PL.POLICY,DG.ROOT,home)
    need(list(selected[st['id']])==ids and set(guards[st['id']])==guarded,
         'runner selection or guard complement changed')
    return q


def _scene(project, home, scene, profile, graph, bound, fixed, shared, *, local):
    from studio import next_metadata as NM
    req = contract(scene,profile)
    frames = list(frame_scopes(scene))
    results, requests, manual = {}, [], {}
    for k,stages in bound.items():
        if k in req:
            _bound_role(k,req[k],stages,graph,profile)
    for row in scene['orders']:
        k = row['role']
        rule = req[k]
        deps = _active(row,req,bound)
        record = dict(order_sha256=row['order_sha256'],department=rule.department,
                      status='HELD', missing=[],proposal=None)
        results[k] = record
        if not row['applicable']:
            record.update(status='NOT_APPLICABLE',reason=row['state'])
            continue
        if k in shared:
            record.update(status='DIAGNOSTIC_DECLARATION_ONLY',stage=shared[k])
            continue
        if k in bound:
            _check_edges(row,deps,bound,graph)
            record.update(status='DECLARED_NOT_APPROVED',stages=bound[k])
            continue
        if rule.mode in ('source','supplied'):
            record.update(status='EVIDENCE_REQUIRED',missing=[k],reason='exact supplied '+k+' required')
            continue
        # The factory holds the original dictionary in memory. Replay
        # sees canonical JSON with sorted keys. Preserve semantic edge order.
        missing = [d for key in ('inputs','guards','ancestors','any_direct','any_ancestors',*(('per_request',) if rule.per_request else ()))
                   for d in deps[key] if d not in bound]
        detail = _shape(row,rule,scene)
        if k in FRAMES:
            # Keep a compact deterministic roster, not thousands of paths in
            # every entry report. Expand it only to address actual evidence.
            example = next(frame_orders(row,scene))
            record.update(frame_count=sum((s['stop']-s['start'])//s['step'] for s in frames),
                          first_output=example['output'])
            detail = 'current independent evidence at every exact shot, rate and frame required from '+', '.join(rule.any_direct)
        if not detail and (rule.any_direct or rule.any_ancestors):
            detail = 'independent selection from the exact scoped evidence required'
        if detail:
            manual[k]=detail
        record.update(missing=missing,guards=deps['guards'])
        if k=='source-normalized' and 'source-normalization' in graph[0]:
            record.update(status='DRAFT_ONLY',reason='current signed source normalization required')
        elif rule.optional:
            record.update(status='CONDITIONAL',reason=row['state'])
        elif detail:
            record.update(status='EXACT_SCOPE_REQUIRED',reason=detail)
        elif missing:
            record.update(status='WAIT_DEPENDENCIES',reason='missing required inputs or guards')
        elif _mode(row) in RUN.MEDIA_MODES or _mode(row) in ('sound-stems','local-stems'):
            record.update(status='MEDIA_AUTHORIZATION_REQUIRED',reason='separate current authority required for '+_mode(row))
        elif not local and k not in ('source-normalized','reader-work-orders'):
            record.update(status='WAIT_LOCAL_PLAN',reason='current registered scene and scoped plan required')
        else:
            try:
                q = _offer(project,home,scene,row,rule,deps,bound,graph,
                           fixed.get(k) if _mode(row) in NM.FIXED or
                           (k=='character-source-context' and profile['source_mode']=='typed-text'
                            and profile['character_mode']=='native-generated') else None)
                record.update(status='DECLARATION_READY_NOT_APPROVED',proposal=q)
                requests.append(q)
            except (ValueError,TypeError,KeyError,RUN.Invalid) as e:
                record.update(status='DECLARATION_HELD',reason=str(e)[:200])
                manual[k]=record['reason']
    return dict(scene=scene['scene'],source_plan_sha256=scene['source_plan_sha256'],
                roles=results,frame_scopes=frames,manual_stage_types=manual),requests


def prepare(project, home, orders, expected_sha256, *, scope=None):
    """After factory replay, optionally use an independently pinned role scope.

    Source-local previews cannot authorize a replacement global production plan.
    A multi-scene project needs the existing registered scene continuation.
    """
    from studio import next_metadata as NM, project_factory as PF
    need(orders.get('format')==DO.FORMAT and orders.get('production_blocking') is True
         and all(orders[k] is False for k in ('execution_authorized','provider_authorized','production_release'))
         and orders['orders_sha256']==X.sha({k:v for k,v in orders.items() if k!='orders_sha256'})
         and W.sha(PF.canon(orders))==expected_sha256, 'department orders differ from frozen factory')
    home = Path(home).resolve()
    profile, scenes = orders['profile'], orders['scenes']
    need(scenes and len({s['scene'] for s in scenes})==len(scenes) and
         PC.rates_of(project)==profile['rates'] and
         project.get('render_mode',profile['render_mode'])==profile['render_mode'],
         'stale department delivery profile or duplicate scene')
    graph = PC.project_structure(project,PL.POLICY,DG.ROOT,home)
    by,out = graph[:2]
    roots, diagnostic = _source_graph(project,home,profile,graph)
    from studio import typed_audio_intent as TAI
    if TAI.KIND in by:roots.update(TAI.bindings(project,by,out,home,profile))
    from studio import department_stage_bindings as DB
    preview_roots = DB.prepared_bindings(by,out,profile['rates'],home)
    need(not preview_roots or profile['character_mode']!='supplied', 'foreign preview profile')
    roots.update(preview_roots)
    from studio import typed_preview_requests as TPV
    preview_inputs=TPV.bindings(project,by,out,home) if profile['source_mode']=='typed-text' else {}
    roots.update(preview_inputs)
    from studio import provider_tool_inputs as PTI
    tools=PTI.bindings(project,by,out,home) if profile['source_mode']=='typed-text' else {}
    roots.update(tools)
    source = out['src-story'][0]
    from series.source_text import source_text
    from plan import story
    path = Path(source['path'])
    need(path.is_relative_to(home) and path.suffix.lower() in ('.txt','.json','.md') and
         path==Path(by['src-story']['files'][0]), 'expected local text or chapter metadata')
    digest, raw = W.regular(str(path),'current source',capture=True)
    text,chapter=source_text(raw,profile['source_mode'])
    need(digest==source['hash'] and story.text_source(text,'typed story')['sha256']==profile['source_sha256'],
         'foreign department source')
    # In a partial graph the independent candidates must still be the ones
    # whose comparison supplied the orders. A fresh container hash alone
    # cannot turn a substituted reading into current source evidence.
    from plan import readings as RD
    def reader(label):
        sid = ROOTS[label]
        need(sid in by,'missing independent reader root '+label)
        info = out[sid][0]
        p = Path(info['path'])
        need(p.is_relative_to(home) and p==Path(by[sid]['files'][0]) and
             p.suffix.lower() in ('.json','.txt'), 'exact local reader metadata required')
        pin, data = W.regular(str(p),label,capture=True)
        need(pin==info['hash'],'changed current reader source '+label)
        return data
    review = W.exact_json(reader('reader-review'),'review') if 'reader-review' in roots else None
    compared = RD.compare(text,[reader('reader-first'),reader('reader-second')],
                          W.exact_json(reader('reader-register'),'register'),
                          review=review,chapter_request=chapter)
    need(not (compared['disagreements'] or compared['ungrounded'] or compared['reading']['unresolved'])
         and X.sha(compared['reading'])==profile['reading_sha256'], 'foreign or unresolved department reading')
    from studio import typed_plan_bindings as TP
    fixed, bound, local_rows = {}, roots, {}
    if scope is not None:
        scope_raw, pin = scope
        scope = PC.scope_data(scope_raw,pin,PC.canon(project),project)
        # Never collapse per-scene role IDs into a single-world binding.
        if TP.FIELD in scope:
            local_rows=TP.department_inputs(project,scope,home,graph,orders,text,compared)
        else:
            need(len(scenes)==1 and sorted(scope['cast'])==sorted(scenes[0]['actors']) and
                 all(scope.get(k)==profile[k] for k in DO.CHOICES) and
                 scope['bindings'].get('source')==['src-story'],
                 'production bindings require a single matching scene and explicit profile')
        base = NM.propose(PC.canon(project),scope_raw,pin,home)
        fixed = {r['role']:r for r in base['roles']}
        bound = scope['bindings']
        need(all(bound.get(k)==ids for k,ids in roots.items() if k!='department-work-profile'),
             'missing current factory source bindings')
    elif profile['source_mode']=='typed-text' and 'source-normalization' not in by:
        # One raw source role serves all projected scenes. Ask next-metadata
        # once; never append one global normalizer per scene.
        cast = sorted({a for scene in scenes for a in scene['actors']})
        source_project = dict(project,render_mode=profile['render_mode'])
        # Keep every required sound binding in a partial production scope.
        # A raw intent by itself must still fail exact proof validation.
        known = {'source':['src-story'],**tools,**preview_inputs,**preview_roots}
        if TAI.KIND in by:
            known.update({k:roots[k] for k in (TAI.KIND,TAI.INTENT,'department-work-profile')})
        assigned = {sid for ids in known.values() for sid in ids}
        partial = dict(format=PC.FORMAT,project=project['name'],project_sha256=PC.digest(source_project),
                       source_sha256=digest,cast=cast,bindings=known,
                       auxiliary=[k for k in by if k not in assigned],
                       environment_mode=PC.environment_profile(profile['character_mode'],profile['render_mode']),
                       **{k:profile[k] for k in DO.CHOICES})
        base = NM.propose(PC.canon(source_project),PC.canon(partial),PC.digest(partial),home)
        fixed = {r['role']:r for r in base['roles'] if r['role']=='source-normalized'}
    shared = {}
    if profile['source_mode']=='typed-text' and 'reading-normalization' in by:
        shared = {k:(RUN.DEPARTMENT_ROSTER_MODE if k==TYPED[-1] else k) for k in TYPED}
    reports, requests = [], list(diagnostic)
    for scene in scenes:
        report, proposed = _scene(project,home,scene,profile,graph,bound,fixed,shared,local=scope is not None and not local_rows)
        if local_rows:
            proposed.extend(TP.department_scene(project,home,graph,profile,scene,
                                                 local_rows[scene['scene']],bound,report))
        if profile['character_mode']!='supplied':
            from studio import department_stage_bindings as DB
            preview=DB.preview_roster(scene,profile)
            # Canonical JSON keys must survive disk replay.
            preview['frame_counts']={str(k):v for k,v in preview['frame_counts'].items()}
            report['preview']=preview
        reports.append(report)
        for request in proposed:
            if request not in requests:
                requests.append(request)
    if local_rows:
        from studio import typed_shot_requests as TSR
        requests.extend(TSR.propose(project,home,graph,profile,scenes,local_rows,bound,reports))
        from studio import typed_picture_requests as TPR
        requests.extend(TPR.propose(project,home,graph,profile,scenes,local_rows,bound,reports))
    if requests:
        # Check the union for conflicting output paths, even when each
        # independent request would have extended the graph in isolation.
        DG.extend(project,requests,home,render_mode=profile['render_mode'])
    gates = PL.POLICY['gates']
    evidence = {}
    for scene in scenes:
        for row in scene['orders']:
            for kind,_ in row['kinds']:
                if kind not in evidence:
                    have = gates.get(kind,{})
                    evidence[kind] = {k:dict(version=have.get(k),signer=PL.POLICY['human'].get(k))
                                      for k in sorted(set(have)|PC.GATE_FLOOR.get(kind,set()))}
    return dict(format=FORMAT,orders_sha256=expected_sha256,project_sha256=PC.digest(project),
                scenes=reports,checks=evidence,holds=orders['holds'],
                bundle=dict(format=DG.RULES,render_mode=profile['render_mode'],requests=requests),
                execution_authorized=False,provider_authorized=False,media_authorized=False,
                production_ready=False,production_release=False)


def registered(project, home, continuation):
    """Map actual chapter-local orders to the existing continuation's declarations.

    Call immediately after chapter_registered_continuation inside the ordinary
    runner. Local chapter workers have their own required source authority.
    They must never be rebound as global production roles.
    """
    from motion import scene_ordinary_motion as SOM
    from studio import chapter_scene_ordinary as CRO, chapter_scene_completion as CSCO
    from finish import chapter_local_audio_intent as local_audio
    scope = continuation['department_orders']
    need(continuation['can_execute'] is False and continuation['production_release'] is False and
         scope and continuation['production_profile'], 'current registered scene orders required')
    profile = dict(continuation['production_profile'],source_mode='chapter-package',rates=PC.rates_of(project))
    requests = continuation['requests']
    doc = DG.extend(project,requests,home)['project'] if requests else project
    need(doc==continuation['project'],'chapter continuation differs from closed graph')
    by,out,_,anc,selected,guards = PC.project_structure(doc,PL.POLICY,DG.ROOT,home)
    owner = {o['id']:s for s,os in out.items() for o in os}
    local = {z['scene']:z for z in continuation['scenes']}
    need(len(local)==len(continuation['scenes']) and set(scope)<=set(local),
         'missing or duplicate registered scene bindings')
    modes = {'plan':CRO.PLAN,'layout':CRO.LAYOUT,'stage':CRO.STAGE,'motion':SOM.MOTION,'camera':SOM.CAMERA}
    alias = {'shots':'shot_plan','exposure':'xsheet','guides':'guide','approved-native-state-join':'state_join',
             'prop-continuity-production':'prop_proof','source-continuity-requirements':'continuity_requirements',
             'approved-source-continuity':'continuity_ledger','approved-continuity-authoring':'continuity_author',
             'approved-continuity-compile':'continuity_compile','background-layout':'background_layout',
             'environment-art-work-orders':'environment_art_work','render-candidate':'candidate',
             'layer-ledger':'ledger','renderer-backend':'backend','observed-render':'rendered'}
    alias.update({'visual-video@'+str(rate):'video_'+str(rate) for rate in profile['rates']})
    reports = {}
    used = set()
    for key,scene in scope.items():
        z = local[key]
        need(key==scene['scene'],'foreign local department scene')
        req = contract(scene,profile)
        need(all(z.get(k) in owner for k in ('plan','layout','stage','runtime_plan','local_metric','actor_binding')),
             'missing registered chapter planning stage')
        plan = owner[z['plan']]
        need(owner[z['local_metric']] in anc[plan] and list(selected[plan])==[z['runtime_plan']],
             'chapter plan lacks current scene metric or exact runtime')
        for role,kind in [('rigs','skeleton'),('articulations','articulation')]:
            ids=z.get(role)
            need(type(ids) is list and len(ids)==len(scene['actors'])>0 and len(ids)==len(set(ids))
                 and all(i in owner and not by[owner[i]].get('diagnostic') for i in ids)
                 and [i for i,(_,o) in selected[owner[z['actor_binding']]].items() if o['kind']==kind]==ids,
                 'wrong registered actor '+role)
        # Match every available local producer edge before counting a stage.
        # The global audio intent and the chapter-local effects scope are distinct.
        if 'audio_intent' in z:
            need(z['audio_intent'] in owner and RUN.coordinator_mode(by[owner[z['audio_intent']]])==local_audio.MODE,
                 'foreign chapter audio intent')
        for target,required in {**CSCO.EDGES,'actor_visibility':('motion','camera','rigs')}.items():
            if target not in z:continue
            need(z[target] in owner,'undeclared chapter output '+target)
            edges=selected[owner[z[target]]]
            for role in required:
                kind=(CSCO.ROLES | CSCO.MANY)[role]
                exact=z.get(role) if role in CSCO.MANY else [z.get(role)]
                need(exact and [i for i,(_,o) in edges.items() if o['kind']==kind]==exact,
                     'wrong local '+role+' for '+target)
        current, unresolved = {}, {}
        for row in scene['orders']:
            name = row['role']
            if not row['applicable']:
                continue
            rule = req[name]
            value = z.get(alias.get(name,name.replace('-','_')))
            if name=='audio-intent' or not isinstance(value,str) or value not in owner or rule.mode in ('source','supplied'):
                unresolved[name] = dict(reason=row['next_action'],dependencies=row['dependencies'])
                continue
            sid = owner[value]
            st = by[sid]
            need(sid not in used and 'run' in st and not st.get('diagnostic') and
                 Counter(o['kind'] for o in out[sid])==Counter(dict(rule.kinds)),
                 'duplicate, draft or wrong chapter stage '+name)
            if name in modes:
                need(RUN.coordinator_mode(st)==modes[name],'wrong chapter worker '+name)
            else:
                need(st['run'][1] in rule.workers and
                     (row['coordinator'] is None or RUN.coordinator_mode(st)==row['coordinator']),
                     'foreign chapter producer '+name)
            if name in ('layout','stage','motion','camera'):
                need(z['plan'] in selected[sid],'wrong local plan for '+name)
            if name in ('camera','actor-visibility','picture','guides','sound-plan'):
                need(set(z['articulations'])==set(guards[sid]) and
                     [i for i,(_,o) in selected[sid].items() if o['kind']=='skeleton']==z['rigs'],'wrong current rig or articulation guard for '+name)
            if rule.rate is not None:
                need(all(o.get('fps')==rule.rate for o in out[sid]), 'wrong chapter delivery rate')
            used.add(sid)
            current[name]=dict(order_sha256=row['order_sha256'],stage=sid,output=value,
                               selected=list(selected[sid]),guards=list(guards[sid]))
        reports[key]=dict(source_plan_sha256=scene['source_plan_sha256'],declarations=current,
                          outstanding=unresolved,frame_scopes=list(frame_scopes(scene)))
    held=list(continuation['holds'])
    held.extend(dict(scope=key,reason='current local metric return required before department setup')
                for key in local if key not in scope)
    return dict(format=FORMAT,scenes=reports,holds=held,execution_authorized=False,
                media_authorized=False,production_ready=False,production_release=False)
