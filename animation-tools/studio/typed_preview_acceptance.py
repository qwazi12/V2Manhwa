"""Recheck the ordinary drawing guards after all preview declarations exist.

Only the signed runner can replay acceptance. The technical gate reopens
registered JSON and verifies ancestor hashes, measurements and independent
review scope. No drawing, media execution or new approval is granted here.
"""
from gateset import Ctx
from studio import chapter_visual_requests as VR, native_role_selection as NRS
from studio import typed_layout_discovery as D, typed_plan_bindings as TP
from studio import typed_preview_requests as V

DB, PC, need = V.DB, V.PC, V.need
T, MA, MODE = DB.T, D.MA, D.SP.M.MODE


def selection(graph, orders, batches, guides, roots):
    """Resolve exact local drawing guards from DB.preview's resumed batches."""
    by, out, _, _, selected, guards = graph
    owners = {o['id']:(s,o) for s,items in out.items() for o in items}
    scenes, profile = orders['scenes'], orders['profile']
    docs = DB.preview_documents(profile['rates'])
    need(len(scenes)==len(batches)==len(guides)==len(set(guides))>0
         and len({s['scene'] for s in scenes})==len(scenes), 'partial or repeated preview scenes')
    expected = {}
    for scene, batch, g in zip(scenes,batches,guides):
        need(not batch['requests'] and batch['scene']==scene['scene']
             and batch['source_plan_sha256']==scene['source_plan_sha256']
             and {k:p['id'] for k,p in batch['roots'].items()}==dict(roots,guides=g),
             'pending or foreign preview declarations')
        bound = batch['bindings']
        counts = DB.preview_roster(scene,profile)['frame_counts']
        ids = batch['acceptance_guard_ids']
        VR.preview_sources(ids,g,owners,lambda i:selected[owners[i][0]])
        local = set()
        for role, doc in docs.items():
            tag = role[len('preview-request'):]
            i, = bound['preview-acceptance'+tag]
            plan, = bound['preview-technical-plan'+tag]
            align = bound['preview-alignment'+tag]
            visual = bound['preview-visual-judgement'+tag]
            n = counts[doc['rate']]
            need(i not in expected and owners[i][0]==i and owners[plan][0]==plan
                 and not guards[i] and not guards[plan] and not by[i].get('diagnostic')
                 and owners[i][1]['fps']==doc['rate']
                 and list(selected[plan])==[g,roots[role],roots[V.BACKEND]]
                 and len(align)==len(visual)==n and n>0
                 and list(selected[i])==[plan,*align,*visual],
                 'wrong preview plan, rate, pose or frame selection')
            local.add(i)
            expected[i] = dict(plan=plan,guide=g,rate=doc['rate'],pose=doc['pose'],frames=list(range(n)))
        need(set(ids)==local and len(ids)==len(local), 'incomplete or repeated local drawing guards')
    need(set(expected)=={i for i,(_,o) in owners.items() if o['kind']==T.ACCEPT},
         'foreign or missing preview acceptance')
    return expected


def _current(m, project, base_sha, stages, graph, ids):
    MA.active(MODE)
    _, target = D._target(project)
    grant = MA.require(m,project,MODE,target)
    need(grant['project_sha256']==base_sha and m.source_ok()
         and D.Manifest(m.path,project=m.project,trust=m.trust).d==m.d,
         'changed preview grant, source or manifest')
    owners_by_id = {o['id']:sid for sid,outputs in graph[1].items() for o in outputs}
    producers = {owners_by_id[i] for i in ids}
    need(len(ids)==len(set(ids)), 'duplicate declared approval input')
    required = producers.union(*(graph[3][s] for s in producers))
    D._roster(graph,required,stages,grant)
    pins, products, owners = D._records_for(graph,required,ids,m.d['artifacts'],m.d['source'])
    need(all(D.LN.proven(m,i,graph[0][owners[i][0]]) for i in products),
         'unproven preview producer or ancestor')
    D.CEL.approved(None,m,ids)
    return pins


def _review(m, project, i, expected, pins):
    v = T.review_decision(m,i)
    need(v and v['verdict']=='PASS' and NRS.witness_default(m,i,'preview-acceptance'),
         'independent current preview witness required')
    rows = T.acceptance_gate(Ctx(PC.ROOT,project,m.file(i),m=m,id=i))
    need([(r['rule'],r['verdict']) for r in rows]==[('PVT-ACCEPT-01','PASS'),('PVT-ACCEPT-02','PASS')],
         'independent preview replay failed')
    scope = v['evidence'][0]['scope']
    target = dict(expected,artifact=pins[i],plan=pins[expected['plan']],guide=pins[expected['guide']])
    need(PC.canon({k:scope[k] for k in target})==PC.canon(target),
         'wrong signed guide, plan, rate, pose or frame coverage')


def after_previews(m,project,home,base_sha,stages,graph,scope,orders,batches,*,project_path=None,review=None):
    """Only from after_guides, after complete local preview graph replay."""
    phase = 'Current signed typed preview scope required.'
    try:
        MA.active(MODE)
        need(type(m) is D.Manifest and m.trust==MA.SG.PINNED.resolve()
             and m.project==project['name'] and PC.hash_ok(base_sha)
             and graph==PC.project_structure(project,DB.PL.POLICY,PC.ROOT,home), phase)
        phase = 'Exact preview guards required for every scene, rate and pose.'
        plans = scope[TP.FIELD]
        need([s['scene'] for s in orders['scenes']]==[r['scene'] for r in plans]
             and orders['profile']['rates']==scope['rates'], phase)
        roots = V.sources(project,home,graph,scope)
        expected = selection(graph,orders,batches,V.guide_ids(graph,plans),roots)
        ids = list(expected)
        phase = 'Current preview records required. A rejected preview needs changed work and independent review.'
        decisions = {i:T.review_decision(m,i) for i in ids}
        phase = 'Current preview readbacks, judgements, producer receipts and independent reviews required.'
        if review is not None:
            from studio import typed_preview_review as P, typed_review_handoff as H
            roster = H.preview_frontier(project)
            need(project_path is None and len(roster)==len(ids) and set(roster)==set(ids),
                 'unmatched review scope or writable preview replay')
            for i in roster:
                if decisions[i] is not None:
                    checked = _current(m,project,base_sha,stages,graph,[i])
                    _review(m,project,i,expected[i],checked)
                    continue
                phase = 'Exact independent preview reviewer assignment and current measurements required.'
                c = Ctx(PC.ROOT,project,m.file(i),m=m,id=i)
                result = P.stage(c,*review,stages=stages)
                MA.active(MODE)
                return dict(D.CA.held('Review exchange only. Separate signed gate replay required.'),
                            review=result,provider_authorized=False,execution_authorized=False)
            return D.CA.held('No pending independent preview review.')
        pins = _current(m,project,base_sha,stages,graph,ids)
        for i, item in expected.items():
            phase = 'Independent preview review must cover the current guide and every frame at {} fps ({}).'.format(
                item['rate'],item['pose'])
            _review(m,project,i,item,pins)
        phase = 'Preview inputs or independent evidence changed during replay.'
        need(_current(m,project,base_sha,stages,graph,ids)==pins,phase)
        MA.active(MODE)
        # Keep the existing multi-scene hold until every world input is
        # separately scoped. The one-world contract has no shared roots.
        if len(plans)!=1 or scope['audio_mode']!='wordless':
            return D.CA.held('Exact world evidence for each original scene and audio mode required.')
        from studio import typed_sound_requests as sound
        phase = 'Current registered world sources, continuity, wind and sound plan approvals required.'
        from studio import typed_cel_requests as cels, typed_state_requests as state
        world = sound.TW.roots(graph,home)
        world.update(state.roots(graph,home))
        existing = {s for s,items in graph[1].items()
                    if any(o['kind'] in (sound.TW.KINDS | sound.MIX_KINDS | cels.KINDS | state.GLOBAL_KINDS | {sound.ROLE}) for o in items)}
        from studio import typed_prop_intake as PI
        existing.update(PI.stages(graph))
        existing.update(s for sources in world.values() for s in sources)
        if cels.ROOT in graph[0]:
            existing.add(cels.ROOT)
        inputs = ids+[o['id'] for s in sorted(existing) for o in graph[1][s]]
        more = sound.TW.continuity_inputs(graph,scope) if len(plans)==1 else []
        if more:
            need(len(inputs)==len(set(inputs)) and len(more)==len(set(more)),phase)
            inputs = list(dict.fromkeys(inputs+more))
        before = _current(m,project,base_sha,stages,graph,inputs)
        doc,requests,holds = sound.mix_batch(project,home,graph,scope,orders)
        if more:
            doc,requests,holds = sound.TW.resume(m,project,home,graph,scope,orders,(doc,requests,holds))
        questions = None
        if len(plans)==1 and not requests and holds and sound.TW.RAW not in world:
            from studio import typed_continuity_proposals as CP
            questions = CP.pending(m,project,home,graph,scope,orders,(doc,requests,holds))
        if not requests and not holds:
            phase = 'Current local and global sound evidence and independent listening required.'
            sound.current_record(m,project,home,base_sha,stages,graph,scope,orders)
            phase = 'Current independent state evidence required for the same local plan.'
            doc,requests,holds = state.global_batch(project,home,graph,scope,orders)
            doc,requests,holds = state.resume(m,project,home,graph,scope,orders,(doc,requests,holds))
        if not requests and not holds:
            phase = 'Current registered painter model, local visibility and preview evidence required.'
            doc,requests,holds = cels.batch(project,home,graph,scope,orders,batches)
            if not requests and any(o['kind']==cels.VR.PC.JOB_KIND
                                    for items in graph[1].values() for o in items):
                from studio import typed_cel_returns as deliveries
                phase = 'Independent drawing and delivery evidence required for the exact jobs.'
                doc,requests,holds = deliveries.after_jobs(
                    m,project,home,base_sha,stages,graph,scope,orders,batches)
        need(_current(m,project,base_sha,stages,graph,inputs)==before,phase)
        MA.active(MODE)
        if requests:
            phase = 'Only exact append-only scene declarations may follow preview acceptance.'
            need(project_path and [s['id'] for s in doc['stages'][len(project['stages']):]]
                 ==[q['id'] for q in requests] and not any(
                 s.get('diagnostic') for s in doc['stages'][len(project['stages']):]),phase)
            result = D.CA.store_next(project_path,doc,base_sha)
            return dict(format=D.CA.FORMAT,status='NEXT_EXACT_GRAPH_PREPARED_NOT_EXECUTED',
                request_count=len(requests),next_project=result,local_plans=plans,
                holds=[*holds,dict(scope='typed-scenes',reason='Fresh exact authorization and independent checks required.')],
                execution_authorized=False,media_authorized=False,provider_authorized=False,
                production_ready=False,release_authorized=False,executed_next_graph=False)
        if holds:
            return dict(D.CA.held(phase),holds=holds,
                        **({'continuity_questions':questions} if questions else {}))
        return D.CA.held('Current painter model and exact local cel work orders required after preview review.')
    except (ValueError,KeyError,TypeError,IndexError,AttributeError,OSError,D.Blocked,D.RUN.Invalid,D.CEL.Hold):
        return D.CA.held(phase)
